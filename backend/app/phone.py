"""Lógica de conversación telefónica común a las llamadas reales (Asterisk/SIP) y a las de la app.

Cada llamada tiene su propio registro, contexto, historial, agente, estado, transferencias y resultado:
no se comparte nada entre llamadas.
"""
import asyncio
import os
import re
import time
from typing import Any, Dict, List, Optional

from . import brand, context as pctx, convo, agents, config, crm, db, engine, events, knowledge, llm, talker, voice

GREETING = "Hola, gracias por llamar a Island Crew. Soy {name}, tu asistente virtual con inteligencia artificial. ¿En qué te puedo ayudar?"
REC_NOTICE = " Te informo de que esta llamada se graba para mejorar la atención."
OUTCOMES = {"RESOLVED": "Atendida", "TRANSFERRED": "Transferida", "MESSAGE": "Mensaje / devolución", "ABANDONED": "Colgada sin atender",
            "FAILED": "Error técnico", "HUMAN": "Pasada a una persona"}


def _call(call_id: str) -> Dict[str, Any]:
    c = db.one("SELECT * FROM calls WHERE id=?", (call_id,))
    if not c:
        raise KeyError("Llamada no encontrada")
    c["transcript"] = db.jload(c["transcript"], [])
    c["transfers"] = db.jload(c["transfers"], [])
    c["metrics"] = db.jload(c.get("metrics"), {}) or {}
    return c


def by_uuid(uuid: str) -> Optional[Dict[str, Any]]:
    r = db.one("SELECT id FROM calls WHERE uuid=?", (uuid,))
    return _call(r["id"]) if r else None


def extensions() -> List[Dict[str, Any]]:
    out = []
    for d in agents.departments():
        mgr = agents.get(d["manager_id"]) if d["manager_id"] else None
        active = db.query("SELECT id FROM calls WHERE extension=? AND status='ACTIVE'", (d["extension"],))
        out.append({"extension": d["extension"], "department": d["code"], "name": d["name"], "emoji": d["emoji"],
                    "agent_id": mgr["id"] if mgr else None, "agent_name": mgr["name"] if mgr else None,
                    "voice": mgr["voice"] if mgr else None, "language": mgr["language"] if mgr else "es",
                    "available": bool(mgr and agents.available(mgr)) and not d["paused"],
                    "active_calls": [a["id"] for a in active], "current_call": active[0]["id"] if active else None})
    return out


def _add(call_id: str, who: str, text: str, ext: str) -> None:
    c = _call(call_id)
    c["transcript"].append({"ts": time.time(), "who": who, "text": text, "ext": ext})
    db.execute("UPDATE calls SET transcript=? WHERE id=?", (db.jdump(c["transcript"]), call_id))
    events.emit("call.utterance", data={"call_id": call_id, "who": who, "text": text, "ext": ext})


def set_metric(call_id: str, key: str, value: Any) -> None:
    c = _call(call_id)
    m = c["metrics"]
    if isinstance(m.get(key), list):
        m[key].append(value)
    elif key.endswith("_ms"):
        m[key] = [value]
    else:
        m[key] = value
    db.execute("UPDATE calls SET metrics=? WHERE id=?", (db.jdump(m), call_id))


def _greeting(a: Dict[str, Any], dep_name: str) -> str:
    g = (brand.load()["welcome"] or brand.t(GREETING)).format(name=a["name"], dep=dep_name)
    if db.setting_int("recording_enabled") and db.setting_int("recording_disclosure"):
        g += REC_NOTICE
    return g


def _check_open() -> None:
    if not db.setting_int("calls_enabled") or db.setting_int("emergency_stop"):
        raise RuntimeError("Las llamadas IA están desactivadas (parada de emergencia o Seguridad)")


def _create(ext: Dict[str, Any], caller: str, mode: str, uuid: Optional[str] = None, number: Optional[str] = None,
            name: Optional[str] = None, channel: Optional[str] = None) -> Dict[str, Any]:
    cid = db.next_id("CALL")
    direction = "INTERNAL" if (number or "").isdigit() and len(number or "") <= 4 else ("INBOUND" if number else "APP")
    now = time.time()
    db.execute("INSERT INTO calls(id,caller,extension,agent_id,status,started_at,answered_at,mode,uuid,caller_number,caller_name,direction,channel) "
               "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (cid, caller, ext["extension"], ext["agent_id"], "ACTIVE", now, now, mode, uuid, number, name, direction, channel))
    a = agents.get(ext["agent_id"])
    agents.set_status(a["id"], "ON_CALL", f"En llamada {cid}")
    g = _greeting(a, ext["name"])
    try:
        known = crm.lookup(number) if number else None
        internal = len(re.sub(r"\D", "", number or "")) <= 4  # extensiones internas (1001…): sin memoria de «cliente conocido» (contaminaba las pruebas)
        known = None if internal else known
        kctx = crm.caller_context(number) if number and not internal else ""
        if kctx:
            db.execute("UPDATE calls SET context=? WHERE id=?", (kctx, cid))
            if known and known.get("name") and len(re.sub(r"\D", "", number or "")) > 4:  # no a extensiones internas (1001 = «Tu Mac (Linphone)»)
                g = f"¡Hola de nuevo, {known['name']}! " + g
    except Exception:  # noqa: BLE001
        pass
    _add(cid, a["id"], g, ext["extension"])
    events.emit("call.started", actor=caller, agent=a["id"], department=ext["department"],
                details={"call": cid, "ext": ext["extension"], "mode": mode, "from": number})
    prewarm(a, mode)
    return _call(cid)


def _voice_call_active() -> bool:
    """¿Hay alguien hablando ahora? (los trabajos de fondo de la IA esperan; ver llm.yield_to_calls)"""
    return bool(db.one("SELECT 1 AS x FROM calls WHERE status='ACTIVE' AND mode IN ('VOICE','SIP') LIMIT 1"))


llm.LIVE_PROBE = _voice_call_active


def prewarm(a: Optional[Dict[str, Any]], mode: str = "VOICE") -> None:
    """Mientras el agente saluda, la IA ya lee su parte fija del prompt: así la primera respuesta llega mucho antes
    (Ollama reutiliza lo leído en el turno siguiente)."""
    if not a or llm._provider is not None:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    dummy = {"context": "", "transfers": [], "task_id": None, "extension": "", "transcript": [], "mode": mode, "metrics": {}}

    async def _go() -> None:
        try:
            static, _ = _turn_prompt(dummy, a, "")
            await llm.chat_stream_json([{"role": "system", "content": call_system_prompt(a, lean=mode in ("VOICE", "SIP")) + "\n\n" + static},
                                        {"role": "user", "content": "."}], None, model=a["model"], num_predict=1, timeout=60)
        except Exception:  # noqa: BLE001
            pass
    loop.create_task(_go())


# ---------------- Llamadas desde la app (modo texto / micrófono del Mac) ----------------
def start(extension: str, caller: str = "Propietario", mode: str = "TEXT") -> Dict[str, Any]:
    _check_open()
    ext = next((e for e in extensions() if e["extension"] == extension), None)
    if not ext:
        raise ValueError("Extensión inexistente")
    if not ext["available"]:
        raise RuntimeError(f"La extensión {extension} no está disponible ahora")
    c = _create(ext, caller, mode)
    if mode == "VOICE" and voice.tts_available():
        voice.speak_sequence([(c["transcript"][-1]["text"], voice_spec(agents.get(ext["agent_id"])))])
    return c


# ---------------- Llamadas reales desde Asterisk ----------------
def active_ai_calls() -> int:
    return db.scalar("SELECT COUNT(*) FROM calls WHERE status='ACTIVE' AND mode='SIP'") or 0


def sip_register(uuid: str, extension: str, number: str = "", name: str = "", channel: str = "") -> str:
    """Respuesta para el plan de marcación: OK | REC | BUSY | MSG."""
    if not db.setting_int("calls_enabled") or db.setting_int("emergency_stop"):
        events.emit("call.refused", details={"uuid": uuid, "reason": "llamadas IA desactivadas"}, outcome="blocked")
        return "MSG"
    ext = next((e for e in extensions() if e["extension"] == extension), None)
    existing = by_uuid(uuid)
    if not ext or not ext["available"]:
        if existing:
            _add(existing["id"], "system", f"Extensión {extension} no disponible; se ofrece dejar mensaje", extension)
        return "MSG"
    if existing:
        if existing["status"] == "QUEUED":
            if active_ai_calls() >= db.setting_int("max_ai_calls"):
                return "BUSY"
            wait = time.time() - (existing["metrics"].get("queued_at") or time.time())
            db.execute("UPDATE calls SET status='ACTIVE', answered_at=?, queue_wait_s=queue_wait_s+? WHERE id=?",
                       (time.time(), wait, existing["id"]))
            a = agents.get(ext["agent_id"])
            _add(existing["id"], a["id"], _greeting(a, ext["name"]), extension)
            events.emit("call.dequeued", details={"call": existing["id"], "wait_s": round(wait)})
        elif existing["extension"] != extension:
            transfer(existing["id"], extension, "Transferida por la centralita", by="pbx")
        return "REC" if db.setting_int("recording_enabled") else "OK"
    if active_ai_calls() >= db.setting_int("max_ai_calls"):
        c = _create(ext, name or number or "Llamante", "SIP", uuid, number, name, channel)
        db.execute("UPDATE calls SET status='QUEUED', transcript='[]', metrics=? WHERE id=?",
                   (db.jdump({"queued_at": time.time()}), c["id"]))
        agents.refresh_idle(ext["agent_id"])
        events.emit("call.queued", details={"call": c["id"], "ext": extension}, outcome="warning")
        return "BUSY"
    _create(ext, name or number or "Llamante", "SIP", uuid, number, name, channel)
    return "REC" if db.setting_int("recording_enabled") else "OK"


def take_next(uuid: str) -> str:
    c = by_uuid(uuid)
    if not c or not c["next_ext"]:
        return ""
    nxt = c["next_ext"]
    db.execute("UPDATE calls SET next_ext=NULL WHERE id=?", (c["id"],))
    return nxt


def short_summary(uuid: str) -> str:
    c = by_uuid(uuid)
    if not c:
        return brand.name()
    txt = (c["context"] or "").split("\n")[-1] or next((x["text"] for x in reversed(c["transcript"]) if x["who"] == "caller"), "")
    txt = re.sub(r"[^\w áéíóúñÁÉÍÓÚÑ,.-]", "", txt)
    return ("IA: " + txt)[:40]


def mark_human(uuid: str, extension: str) -> None:
    c = by_uuid(uuid)
    if c:
        tr = c["transfers"] + [{"ts": time.time(), "from": c["extension"], "to": extension, "by": "pbx", "human": True,
                                "summary": "Cola de personas del departamento"}]
        db.execute("UPDATE calls SET transfers=?, outcome='HUMAN' WHERE id=?", (db.jdump(tr), c["id"]))
        events.emit("call.transferred", details={"call": c["id"], "from": c["extension"], "to": extension, "human": True})


# ---------------- Conversación ----------------
async def say(call_id: str, text: str, interim=None, speak_first=None) -> Dict[str, Any]:
    """Un turno de conversación. `interim(texto)` (opcional) permite decir algo al llamante mientras se consulta
    internamente a otro especialista (en llamadas reales lo usa la sesión de audio)."""
    c = _call(call_id)
    if c["status"] != "ACTIVE":
        raise ValueError("La llamada ya ha terminado")
    if db.setting_int("emergency_stop"):
        end(call_id, "Parada de emergencia")
        raise RuntimeError("Parada de emergencia activa")
    a = agents.get(c["agent_id"])
    _add(call_id, "caller", text, c["extension"])
    prev_agent = next((x["text"] for x in reversed(c["transcript"]) if x["who"] == a["id"]), "")
    try:  # estado de conversación
        if not convo.ENABLED:
            raise RuntimeError('convo off')
        set_metric(call_id, "convo", convo.update(c["metrics"].get("convo"), text, prev_agent))
    except Exception:  # noqa: BLE001 — el estado nunca debe romper una llamada
        pass
    c = _call(call_id)  # incluye ya lo que acaba de decir el llamante
    ctx = pctx.for_call(a, c)  # identidad y permisos de ESTE turno (los fija la aplicación, no el modelo)
    exts = extensions()
    wanted_off = _requested_unavailable(text, exts, a["department"]) if not c["task_id"] else None
    agents.set_status(a["id"], "THINKING", f"Pensando la respuesta ({call_id})")
    static, prompt = _turn_prompt(c, a, text)
    t0 = time.time()
    _lean = c["mode"] in ("VOICE", "SIP")
    set_metric(call_id, "prompt_chars", len(call_system_prompt(a, lean=_lean)) + len(static) + len(prompt))
    first: Dict[str, Any] = {"text": None, "ms": None}
    if c["mode"] == "VOICE" and speak_first is None and voice.tts_available():
        async def speak_first(s1: str, _a=a, _c=c) -> None:  # manos libres: se dice con la voz del agente actual
            voice.speak_sequence([(s1, voice_spec(_a))], lang=(_c.get("language") or "es")[:2])

    async def _on_text(full: str) -> None:
        # En cuanto la primera frase de la respuesta está escrita, se dice (sin esperar al resto)
        if first["text"] is not None or speak_first is None:
            return
        part = llm.partial_reply(full)
        s1 = convo.speakable(part, c["metrics"].get("convo"), text) if convo.ENABLED else llm.first_sentence(part)
        if s1 and not _placeholder(s1):
            first["text"], first["ms"] = s1, round((time.time() - t0) * 1000)
            try:
                await speak_first(s1)
            except Exception:  # noqa: BLE001
                pass
    try:
        out = await asyncio.wait_for(llm.chat_stream_json([{"role": "system", "content": call_system_prompt(a, lean=_lean) + "\n\n" + static},
                                                           {"role": "user", "content": prompt}], _on_text,
                                                          model=a["model"], temperature=0.3, num_predict=(110 if c["mode"] in ("VOICE", "SIP") else 260)), timeout=45)
    except Exception as e:  # noqa: BLE001 — nunca dejar la llamada colgada en silencio
        reply = "Disculpa, ahora mismo tengo un problema técnico. He tomado nota de tu mensaje y te devolveremos la llamada lo antes posible."
        t = engine.create_task(f"Devolver llamada {call_id}", f"Llamada a ext {c['extension']} de {c['caller_number'] or c['caller']}. Dijo: {text}",
                               creator=a["id"], department=a["department"], priority=2)
        db.execute("UPDATE calls SET task_id=?, outcome='FAILED' WHERE id=?", (t["id"], call_id))
        add_callback(call_id, t["id"], a["department"], f"Fallo técnico durante la llamada: {text[:200]}", 2)
        _add(call_id, a["id"], reply, c["extension"])
        agents.set_status(a["id"], "ON_CALL", f"En llamada {call_id}")
        events.emit("call.fallback", agent=a["id"], details={"call": call_id, "error": str(e)}, outcome="warning")
        return {**_call(call_id), "reply": reply, "transferred": False, "next": None, "end": False}
    set_metric(call_id, "llm_ms", round((time.time() - t0) * 1000))
    if first["ms"] is not None:
        set_metric(call_id, "first_audio_ms", first["ms"])
    reply = str(out.get("reply") or "").strip()
    if _placeholder(reply):  # el modelo pequeño a veces copia la plantilla en vez de responder: se pide solo la frase
        reply = await _plain_reply(c, a) or ""
    if reply and _is_repeat(c, a, reply):  # el modelo repitió una frase ya dicha: se regenera con aviso
        reply = await _plain_reply(c, a, avoid=reply) or "Perdona, no te he entendido bien. ¿Me lo puedes repetir con otras palabras?"
    reply = reply or "¿Podrías repetirlo, por favor?"
    if convo.ENABLED:
        reply = convo.clean(reply, c["metrics"].get("convo"), text)
        reply = convo.guard(reply, c["metrics"].get("convo"), text, (c["metrics"].get("convo") or {}).get("lang"))
    lang = str(out.get("language") or "")[:5] or None
    urg = out.get("urgency") if out.get("urgency") in ("low", "normal", "high") else None
    db.execute("UPDATE calls SET language=COALESCE(?,language), urgency=COALESCE(?,urgency) WHERE id=?", (lang, urg, call_id))
    _record_intents(call_id, out.get("intents"))
    tgt = str(out.get("transfer_to") or "").strip()
    if tgt.lower() in ("null", "none", "no", "código", "codigo"):
        tgt = ""
    asked = _explicit_request(text, a["department"])
    if asked and not tgt:
        # Petición explícita («pásame con ventas», «quiero hablar con una persona»): regla fija aunque el modelo no la marque
        tgt = asked
        if not out.get("summary_for_transfer"):
            out["summary_for_transfer"] = f"El cliente pidió: {text[:200]}"
    if tgt and convo.ENABLED and convo.keeps_conversation(c["metrics"].get("convo"), a["department"], bool(asked)):
        tgt = ""  # un solo cerebro atiende esta conversación: no se pasa a otro agente sin que el cliente lo pida
    summary = str(out.get("summary_for_transfer") or text)

    # Consulta interna a otro especialista sin transferir al llamante (tipo B)
    cons = out.get("consult")
    if not tgt and isinstance(cons, dict) and cons.get("question") and agents.can_use(a, "consultar_especialista") and pctx.allowed(ctx, "consult"):
        code = agents.resolve_department(str(cons.get("department") or ""))
        if code and code != a["department"] and len(c["metrics"].get("consults") or []) < 3:
            if interim:
                pre = "Dame un momento, lo consulto con mi compañero."
                _add(call_id, a["id"], pre, c["extension"])
                try:
                    await interim(pre)
                except Exception:  # noqa: BLE001
                    pass
            answer = await consult(call_id, a, code, str(cons["question"])[:400])
            if answer:
                reply = await _reply_after_consult(c, a, code, answer) or reply

    if wanted_off and not tgt.upper().startswith(("OWNER", "HUMAN")):
        # El cliente pidió un departamento que no está disponible: se toma el mensaje para ese departamento
        # (regla fija; no se le pasa a otro departamento sin que lo acepte).
        if agents.resolve_department(tgt) != wanted_off:
            dname = next((e["name"] for e in exts if e["department"] == wanted_off), wanted_off)
            reply = f"Lo siento, {dname} no está disponible ahora mismo."
        tgt = wanted_off

    transferred, nxt = False, None
    if tgt.upper() == "OWNER" or tgt.upper().startswith("HUMAN"):
        if agents.can_use(a, "transferir_llamada") and pctx.allowed(ctx, "transfer"):
            reply, nxt = _to_human(call_id, c, a, tgt, reply, summary)
            transferred = nxt is not None
        else:
            _add(call_id, a["id"], reply, c["extension"])
    elif tgt:
        code = agents.resolve_department(tgt)
        allowed = db.jload(a.get("transfer_targets"), []) or []
        if code and code != a["department"] and agents.can_use(a, "transferir_llamada") and pctx.allowed(ctx, "transfer"):
            dest = next((e for e in exts if e["department"] == code), None)
            if dest and dest["available"] and (not allowed or code in allowed or code == "RECEPTION"):
                agents.set_status(a["id"], "TRANSFERRING", f"Transfiriendo {call_id} a {dest['name']}")
                _add(call_id, a["id"], reply, c["extension"])
                transfer(call_id, dest["extension"], summary, by=a["id"])
                transferred, nxt = True, dest["extension"]
                if c["mode"] != "SIP":  # en la app el compañero contesta enseguida; en SIP lo hace al llegar la llamada
                    b = agents.get(dest["agent_id"])
                    _add(call_id, b["id"], handoff_greeting(b, dest["name"], summary), dest["extension"])
                    a = b
            else:
                why = "no está disponible ahora mismo" if not (dest and dest["available"]) else "no atiende esta consulta por teléfono"
                dname = dest["name"] if dest else code
                reply = (reply if "no está disponible" in reply else reply + f" {dname} {why}.") \
                    + " He tomado nota de tu mensaje y te devolverán la llamada lo antes posible."
                t = engine.create_task(f"Devolver llamada {call_id}", f"Petición para {code}: {summary}", creator=a["id"], department=code, priority=2)
                db.execute("UPDATE calls SET task_id=?, outcome='MESSAGE' WHERE id=?", (t["id"], call_id))
                _note_task_dep(call_id, code)
                add_callback(call_id, t["id"], code, summary, 2)
                _add(call_id, a["id"], reply, c["extension"])
        else:
            _add(call_id, a["id"], reply, c["extension"])
    else:
        _add(call_id, a["id"], reply, c["extension"])

    if pctx.allowed(ctx, "create_lead"):
        _maybe_brief(call_id, a, out.get("brief"), urg)
    ct = out.get("create_task")
    if isinstance(ct, dict) and ct.get("title") and pctx.allowed(ctx, "create_task"):
        try:
            t = engine.create_task(str(ct["title"])[:150], f"{ct.get('description', '')}\n\nOrigen: llamada {call_id} ({c['caller_number'] or c['caller']})",
                                   creator=a["id"], department=a["department"], priority=1 if urg == "high" else 2)
            db.execute("UPDATE calls SET task_id=COALESCE(task_id,?), outcome=COALESCE(outcome,'MESSAGE') WHERE id=?", (t["id"], call_id))
            _note_task_dep(call_id, a["department"])
            if ct.get("callback"):
                add_callback(call_id, t["id"], a["department"], str(ct.get("description") or ct["title"]), 1 if urg == "high" else 2)
        except (RuntimeError, ValueError):
            pass
    c = _call(call_id)
    cur = agents.get(c["agent_id"])
    if cur:
        agents.set_status(cur["id"], "ON_CALL", f"En llamada {call_id}")
    if c["mode"] == "VOICE" and voice.tts_available():
        # Todas las frases nuevas de los agentes (respuesta y, si hubo transferencia, el saludo del especialista),
        # cada una con la voz de quien la dice
        last_caller = max(i for i, x in enumerate(c["transcript"]) if x["who"] == "caller")
        items = [(x["text"], voice_spec(agents.get(x["who"]))) for x in c["transcript"][last_caller + 1:]
                 if x["who"] not in ("caller", "system")]
        if first["text"] and items and items[0][0].startswith(first["text"]):
            items[0] = (items[0][0][len(first["text"]):].strip(), items[0][1])  # la primera frase ya se dijo
        voice.speak_sequence(items, lang=(c.get("language") or "es")[:2])
    end_call = (out.get("end_call") is True or (convo.ENABLED and convo.wants_hangup(text))) and not transferred
    if end_call and c["mode"] != "SIP":
        end(call_id, "Finalizada por el agente")
    return {**_call(call_id), "reply": reply, "transferred": transferred, "next": nxt, "end": end_call,
            "spoken_prefix": first["text"] if first["text"] and reply.startswith(first["text"]) else None}


_PLACEHOLDERS = ("lo que dices", "lo que le dices", "tu respuesta", "respuesta al cliente", "...", "…", "string", "reply")


def _placeholder(reply: str) -> bool:
    r = re.sub(r"[^\wáéíóúñ ]", "", (reply or "").lower()).strip()
    return not r or r in [re.sub(r"[^\wáéíóúñ ]", "", p) for p in _PLACEHOLDERS] or r.startswith("lo que dices")


def _norm_reply(t: str) -> str:
    return re.sub(r"[^a-záéíóúñü0-9 ]", "", (t or "").lower()).strip()


def _is_repeat(c: Dict[str, Any], a: Dict[str, Any], reply: str) -> bool:
    n = _norm_reply(reply)
    prev = [_norm_reply(x["text"]) for x in c["transcript"] if x["who"] == a["id"]][-4:]
    return bool(n) and n in prev


async def _plain_reply(c: Dict[str, Any], a: Dict[str, Any], avoid: str = "") -> Optional[str]:
    hist = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'Tú'}: {x['text']}" for x in c["transcript"][-10:] if x["who"] != "system")
    if avoid:
        hist += f"\n(No repitas esta frase, ya la dijiste: «{avoid}». Responde de forma distinta y concreta a lo ÚLTIMO que dijo el cliente.)"
    try:
        out = await asyncio.wait_for(llm.chat_json([
            {"role": "system", "content": call_system_prompt(a)},
            {"role": "user", "content": f"Conversación telefónica:\n{hist}\n\nEscribe tu siguiente frase para el cliente (máximo 2 frases). "
                                        'Responde SOLO JSON {"reply": "<tu frase>"}'}], model=a["model"], temperature=0.4), timeout=25)
        r = str(out.get("reply") or "").strip()
        return None if _placeholder(r) or r.startswith("<") else r
    except Exception:  # noqa: BLE001
        return None


_ASK = re.compile(r"\b(hablar|habla|hable|pasa|p[aá]same|pasarme|ponme|ponerme|comunica|comunicarme|transfiere|transferir|"
                  r"conectar|con[eé]ctame|llamar)\b[^.?!]{0,40}?\bcon\b\s+(?:el|la|los|las|un|una|alguien\s+de)?\s*"
                  r"(?:departamento|[aá]rea|equipo|secci[oó]n)?\s*(?:de|del)?\s*([\wáéíóúñ]+)", re.I)


def _explicit_request(text: str, own_dep: str) -> Optional[str]:
    """«Quiero hablar con ventas», «pásame con administración», «ponme con una persona» → destino."""
    t = (text or "").lower()
    if re.search(r"\b(una persona|un humano|alguien real|persona real|un responsable|el dueño|el propietario)\b", t) and \
            re.search(r"\b(hablar|pasa|p[aá]same|ponme|quiero|prefiero)\b", t):
        return "OWNER"
    m = _ASK.search(t)
    if m:
        code = agents.resolve_department(m.group(2))
        if code and code != own_dep:
            return code
    return None


def voice_spec(a: Optional[Dict[str, Any]]) -> Optional[str]:
    """«Voz1,Voz2@velocidad» — la primera voz instalada de la lista, a la velocidad del agente."""
    if not a:
        return None
    rate = int(a.get("voice_rate") or 0)
    return f"{a.get('voice') or ''}@{rate}" if rate else (a.get("voice") or None)


def call_system_prompt(a: Dict[str, Any], lean: bool = False) -> str:
    """Prompt de llamada propio de cada agente (identidad, personalidad y rol), corto para responder rápido."""
    from . import voicecenter
    dep = agents.department(a["department"])
    persona = a.get("call_prompt") or a["role"]
    extra = f"\nInstrucciones del propietario: {a['instructions']}" if a.get("instructions") else ""
    bd = dict(brand.load())
    if lean and bd.get("business_description"):  # voz: solo el párrafo en español (la copia en inglés duplica el prompt y retrasa la 1.ª respuesta)
        bd["business_description"] = bd["business_description"].split("\n\n")[0].strip()
    about = (f"\nSobre {bd['company_name']}: {bd['business_description']}" if bd["business_description"] else "") + \
            (f"\nHorario: {bd['business_hours']}." if bd["business_hours"] else "") + \
            "\nCómo funciona para quien busca trabajo: en la web islandcrew.es puede crear su currículum; así se carga en nuestra web, vemos su perfil y evaluamos qué oferta le encaja mejor. Explícalo así cuando pregunten por la web, por apuntarse o por trabajo." + \
            "\nWeb oficial: islandcrew.es (correo: hola@islandcrew.es). Si preguntan qué es Island Crew, la web o cómo apuntarse, respóndelo con esto y con lo anterior; nunca digas que no tienes información de Island Crew."
    playbook = '' if lean else crm.sales_playbook()
    return brand.t(f"Eres {a['name']}, {a['position']} de Island Crew ({dep['name'] if dep else a['department']}). "
                   f"Personalidad: {a['personality']}. Estilo: {a['style']}.\n{persona}\n{voicecenter.COMMON_RULES}\n{talker.persona(a['department'])}\n{playbook}{extra}") + about


def _turn_prompt(c: Dict[str, Any], a: Dict[str, Any], text: str):
    """Devuelve (parte fija, parte de este turno). La parte fija va en el mensaje de sistema y no cambia entre turnos,
    así Ollama reutiliza lo ya procesado y solo lee lo nuevo de la conversación (responde mucho antes)."""
    from . import voicecenter
    reg = voicecenter.registry()
    descs = {d["code"]: d["description"] for d in agents.departments()}
    allowed = db.jload(a.get("transfer_targets"), []) or []
    ai_lines = "\n".join(
        f"- {r['code']}: {r['agent_name']} — {descs.get(r['code'], '')[:48]}"
        f"{'' if r['available'] else ' (NO disponible)'}"
        for r in reg["ai"] if r["code"] != a["department"] and (not allowed or r["code"] in allowed or r["code"] == "RECEPTION"))
    hum = [h for h in reg["humans"] if h["enabled"]]
    hum_lines = "\n".join(f"- HUMAN:{h['id']}: {h['name']}, {h['role'] or 'equipo'}" + ("" if h["available"] else f" (NO disponible: {h['why']})")
                          for h in hum) or "- ninguna persona configurada"
    lean = c.get("mode") in ("VOICE", "SIP")
    if lean:  # voz: JSON mínimo y prompt corto → respuesta mucho más rápida (los datos del cliente se extraen al colgar)
        static = (f"Puedes pasar la llamada a:\n{ai_lines}\n{hum_lines}\n"
                  "Pasa la llamada solo si el cliente lo pide o es claramente de otro especialista (código en transfer_to; HUMAN:n para una persona). "
                  "Si pide un departamento NO disponible, pon su código igualmente.\n"
                  "ESCUCHA DE VERDAD: responde a lo que el cliente dice AHORA, antes que a tu guion. Nunca repitas una pregunta ya hecha ni insistas si se niega a un dato (acéptalo: «sin problema»). "
                  "Si dice dónde está (p. ej. Alemania) o algo que no encaja con tu pregunta, adáptate: Island Crew empieza en Canarias y hostelería/turismo, pero puede registrarse igualmente en islandcrew.es y crear su currículum; si su oficio no es de hostelería, dilo con honestidad (no inventes ofertas). "
                  "Si no entiendes algo, di qué has entendido y pide solo lo que falta, una vez.\n"
                  'Responde SOLO este JSON: {"reply": "tu frase corta al cliente", "transfer_to": null, "end_call": false}')
    else:
      static = (f"Especialistas IA a los que puedes transferir o consultar:\n{ai_lines}\n"
              f"Personas reales del equipo:\n{hum_lines}\n"
              "Transfiere solo si otro especialista es claramente el adecuado y dilo con una frase natural (sin hablar de sistemas internos). "
              "Si el cliente pide un departamento NO disponible, pon su código en transfer_to: el sistema tomará el mensaje. "
              "Si pide hablar con una persona, usa HUMAN:n (o OWNER). Usa consult para preguntar algo a otro especialista sin transferir. "
              "Rellena brief solo con datos que el cliente haya dicho de verdad.\n"
              "Campos de tu respuesta:\n"
              "- reply: lo que le dices AHORA al cliente, con tus palabras (máximo 2 frases cortas; empieza por una frase breve).\n"
              "- transfer_to: si el cliente pide hablar con un departamento o su consulta es de otro especialista, el CÓDIGO de la lista "
              "(p. ej. SALES, WEB, ADMIN); HUMAN:n para una persona; si no, null.\n"
              "- summary_for_transfer: quién llama, qué quiere y qué datos ya ha dado.\n"
              "- intents: CÓDIGOS de todo lo que pide. language: idioma del cliente (es, en, de, it…). urgency: low, normal o high.\n"
              "- consult: {\"department\": CÓDIGO, \"question\": pregunta} solo si necesitas preguntar algo a otro especialista; si no, null.\n"
              "- brief: {\"department\": CÓDIGO, \"title\": título, \"collected\": {dato: valor dicho por el cliente}, \"missing\": [datos que faltan]} o null.\n"
              "- create_task: {\"title\": ..., \"description\": ..., \"callback\": true/false} o null. end_call: true solo si el cliente se despide.\n"
              'Responde SOLO con este JSON relleno: {"reply": "", "transfer_to": null, "summary_for_transfer": "", "intents": [], '
              '"language": "es", "urgency": "normal", "consult": null, "brief": null, "create_task": null, "end_call": false}')
    if convo.ENABLED:
        static += "\n" + convo.STYLE
    cstate = convo.state_block(c["metrics"]["convo"], text) if c["metrics"].get("convo") else ""
    ctx = c["context"] or ""  # texto de contexto (cliente conocido / resumen de transferencia)
    pc = pctx.for_call(a, c)  # permisos de este turno (no es texto del prompt)
    docs = knowledge.search(text, department=a["department"], limit=2) if agents.can_use(a, "buscar_conocimiento") and pctx.allowed(pc, "read:business_knowledge") else []
    doc_txt = "\n".join(f"[Fuente: {d['title']}] {d['text'][:(300 if lean else 500)]}" for d in docs)
    done = [f"transferencia {t['from']}→{t['to']}" for t in c["transfers"]] + ([f"tarea {c['task_id']} creada"] if c["task_id"] else [])
    history = "\n".join(f"{'Cliente' if x['who'] == 'caller' else ('Sistema' if x['who'] == 'system' else 'Tú')}: {x['text']}"
                        for x in c["transcript"][-(8 if lean else 12):])
    # OJO: el bloque de estado y los documentos van ANTES de la conversación y la conversación va la última. Probado con el modelo
    # real: poner la conversación antes (para que Ollama reutilice más caché, ~0,5-1 s por turno) hizo que repitiera respuestas
    # en 6 de 6 ejecuciones de «correcciones_es» (0 de 6 con este orden). La calidad pesa más que ese ahorro.
    dynamic = (f"Llamada entrante en tu extensión {c['extension']}.\n"
               + (f"Contexto recibido en la transferencia (no lo vuelvas a preguntar): {ctx}\n" if ctx else "")
               + f"Acciones ya realizadas: {', '.join(done) or 'ninguna'}.\n"
               + (cstate + "\n" if cstate else "")
               + (f"Información autorizada de la empresa:\n{doc_txt}\n" if doc_txt else "") + f"Conversación:\n{history}\n\nResponde SOLO con el JSON.")
    return static, dynamic
    # Orden pensado para la caché de Ollama: primero lo que apenas cambia entre turnos (la conversación solo crece por el final),
    # y al final lo que cambia en cada turno (documentos y estado). Así no se vuelve a leer toda la conversación en cada turno.
    dynamic = (f"Llamada entrante en tu extensión {c['extension']}.\n"
               + (f"Contexto recibido en la transferencia (no lo vuelvas a preguntar): {ctx}\n" if ctx else "")
               + f"Acciones ya realizadas: {', '.join(done) or 'ninguna'}.\n"
               + f"Conversación:\n{history}\n"
               + (f"Información autorizada de la empresa:\n{doc_txt}\n" if doc_txt else "")
               + (cstate + "\n" if cstate else "") + "\nResponde SOLO con el JSON.")
    return static, dynamic


def _record_intents(call_id: str, intents: Any) -> None:
    if not isinstance(intents, list):
        return
    c = _call(call_id)
    cur = db.jload(c.get("intents"), []) or []
    for i in intents[:6]:
        code = agents.resolve_department(str(i))
        if code and code not in cur:
            cur.append(code)
    db.execute("UPDATE calls SET intents=? WHERE id=?", (db.jdump(cur), call_id))


def _note_task_dep(call_id: str, dep: str) -> None:
    c = _call(call_id)
    deps = list(c["metrics"].get("task_deps") or [])
    if dep not in deps:
        deps.append(dep)
        set_metric(call_id, "task_deps", deps)


def _maybe_brief(call_id: str, a: Dict[str, Any], brief: Any, urg: Optional[str]) -> None:
    """Brief real con SOLO lo que dijo el cliente; lo desconocido queda como pendiente. Uno por tipo y llamada."""
    from . import voicecenter
    if not isinstance(brief, dict):
        return
    code = agents.resolve_department(str(brief.get("department") or "")) or a["department"]
    collected = {str(k)[:40]: str(v)[:300] for k, v in (brief.get("collected") or {}).items()
                 if v not in (None, "", [], {}) and str(v).strip().lower() not in ("desconocido", "unknown", "null", "n/a")} \
        if isinstance(brief.get("collected"), dict) else {}
    if not collected:
        return
    c = _call(call_id)
    done = list(c["metrics"].get("briefs") or [])
    if code in done:
        return
    missing = [str(m)[:80] for m in (brief.get("missing") or []) if m][:10]
    kind = voicecenter.BRIEF_TYPES.get(code, "Brief")
    title = f"{kind}: {str(brief.get('title') or c['caller_name'] or c['caller_number'] or 'cliente')[:90]}"
    desc = (f"# {kind}\n\nOrigen: llamada {call_id} · {c['caller_number'] or c['caller']} · atendida por {a['name']}\n\n"
            "## Datos recogidos (dichos por el cliente)\n" + "\n".join(f"- **{k}**: {v}" for k, v in collected.items())
            + "\n\n## Pendiente de confirmar\n" + ("\n".join(f"- {m}" for m in missing) or "- (nada indicado)")
            + "\n\nNo se ha comprometido precio, plazo ni resultado con el cliente.")
    try:
        t = engine.create_task(title, desc, creator=a["id"], department=code, priority=1 if urg == "high" else 2)
    except (RuntimeError, ValueError):
        return
    done.append(code)
    set_metric(call_id, "briefs", done)
    db.execute("UPDATE calls SET task_id=COALESCE(task_id,?), outcome=COALESCE(outcome,'MESSAGE') WHERE id=?", (t["id"], call_id))
    _note_task_dep(call_id, code)
    events.emit("call.brief", agent=a["id"], department=code, task_id=t["id"], details={"call": call_id, "type": kind})


async def consult(call_id: str, a: Dict[str, Any], code: str, question: str) -> Optional[str]:
    """Consulta interna a otro especialista: el llamante no la oye. Con tiempo límite y registrada."""
    dep = agents.department(code)
    b = agents.get(dep["manager_id"]) if dep and dep["manager_id"] else None
    if not b or not agents.available(b):
        return None
    c = _call(call_id)
    agents.set_status(a["id"], "CONSULTING", f"Consultando a {b['name']} ({call_id})")
    agents.set_status(b["id"], "CONSULTING", f"Consulta interna de {a['name']} ({call_id})")
    hist = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'Agente'}: {x['text']}" for x in c["transcript"][-6:] if x["who"] != "system")
    t0 = time.time()
    answer = None
    try:
        out = await asyncio.wait_for(llm.chat_json([
            {"role": "system", "content": call_system_prompt(b)},
            {"role": "user", "content": f"Consulta interna de {a['name']} durante una llamada (el cliente no te oye).\n"
                                        f"Conversación reciente:\n{hist}\n\nPregunta: {question}\n"
                                        'Responde SOLO JSON {"answer": "respuesta breve (1-3 frases), sin inventar precios, plazos ni resultados"}'}],
            model=b["model"], temperature=0.3), timeout=25)
        answer = str(out.get("answer") or "").strip()[:600] or None
    except Exception as e:  # noqa: BLE001
        events.emit("call.consult_failed", agent=a["id"], details={"call": call_id, "to": code, "error": str(e)[:200]}, outcome="warning")
    ms = round((time.time() - t0) * 1000)
    consults = list(c["metrics"].get("consults") or []) + [{"to": code, "agent": b["id"], "question": question, "answer": answer, "ms": ms}]
    set_metric(call_id, "consults", consults)
    _add(call_id, "system", f"Consulta interna a {b['name']} ({code}): {question[:120]} → {(answer or 'sin respuesta')[:160]}", c["extension"])
    try:
        engine.send_message(a["id"], b["id"], "REQUEST", f"[Llamada {call_id}] {question}", department=code, subject="Consulta durante llamada")
        if answer:
            engine.send_message(b["id"], a["id"], "RESPONSE", answer, department=a["department"], subject="Respuesta a consulta de llamada")
    except (RuntimeError, ValueError):
        pass
    events.emit("call.consult", agent=a["id"], department=code, details={"call": call_id, "to": b["id"], "ms": ms, "ok": bool(answer)})
    agents.set_status(b["id"], "IDLE", "Disponible")
    agents.refresh_idle(b["id"])
    agents.set_status(a["id"], "ON_CALL", f"En llamada {call_id}")
    return answer


async def _reply_after_consult(c: Dict[str, Any], a: Dict[str, Any], code: str, answer: str) -> Optional[str]:
    hist = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'Tú'}: {x['text']}" for x in c["transcript"][-6:] if x["who"] != "system")
    try:
        out = await asyncio.wait_for(llm.chat_json([
            {"role": "system", "content": call_system_prompt(a)},
            {"role": "user", "content": f"Conversación:\n{hist}\n\nHas consultado internamente al especialista de {code}. Su respuesta: {answer}\n"
                                        "Responde ahora al cliente con lo útil de esa respuesta, máximo 2 frases, sin hablar de sistemas internos. "
                                        'Responde SOLO JSON {"reply": "..."}'}], model=a["model"], temperature=0.3), timeout=25)
        return str(out.get("reply") or "").strip() or None
    except Exception:  # noqa: BLE001
        return None


def _to_human(call_id: str, c: Dict[str, Any], a: Dict[str, Any], tgt: str, reply: str, summary: str):
    """Transferencia a una persona real configurada (tipo C). Si no está disponible, se ofrece devolución (tipo D)."""
    from . import pbx, voicecenter
    s = None
    if tgt.upper().startswith("HUMAN"):
        s = voicecenter.staff_member(tgt.split(":", 1)[-1].strip())
    else:  # OWNER
        owner = db.one("SELECT username FROM sip_accounts WHERE is_owner=1 ORDER BY username")
        s = voicecenter.staff_by_username(owner["username"]) if owner else None
    if not s:
        if tgt.upper() == "OWNER" and c["mode"] != "SIP":
            _add(call_id, a["id"], reply, c["extension"])
            return reply, transfer_owner(call_id, summary)
        msg = "Ahora mismo no hay ninguna persona del equipo disponible para atenderte. ¿Quieres que te devuelvan la llamada?"
        _add(call_id, a["id"], msg, c["extension"])
        return msg, None
    av = voicecenter.human_available(s)
    if not av["ok"] or c["mode"] != "SIP":
        why = av["why"] if not av["ok"] else "desde la app no se puede pasar a una persona"
        msg = f"Ahora mismo {s['name']} no puede atenderte. ¿Quieres que le pida que te devuelva la llamada?"
        _add(call_id, a["id"], msg, c["extension"])
        _add(call_id, "system", f"Transferencia a {s['name']} no realizada: {why}", c["extension"])
        events.emit("call.transfer_failed", agent=a["id"], details={"call": call_id, "to": s["name"], "why": why}, outcome="warning")
        return msg, None
    lead = reply if reply and len(reply) < 200 else f"Te paso con {s['name']}, un momento."
    _add(call_id, a["id"], lead, c["extension"])
    tr = c["transfers"] + [{"ts": time.time(), "from": c["extension"], "to": s["sip_username"], "by": a["id"], "summary": summary,
                            "human": True, "staff": s["name"]}]
    db.execute("UPDATE calls SET transfers=?, context=?, next_ext=?, outcome='HUMAN' WHERE id=?",
               (db.jdump(tr), ((c["context"] or "") + "\n" + summary)[-2000:], s["sip_username"], call_id))
    set_metric(call_id, "return_ext", c["extension"])
    events.emit("call.transferred", agent=a["id"], details={"call": call_id, "from": c["extension"], "to": s["name"], "human": True})
    return lead, s["sip_username"]


def human_failed(uuid: str, ext: str, status: str = "") -> str:
    """La persona no contestó: la llamada vuelve al agente IA anterior, que ofrece devolución (nunca se abandona)."""
    c = by_uuid(uuid)
    if not c or c["status"] != "ACTIVE":
        return ""
    back = c["metrics"].get("return_ext") or c["extension"] or "100"
    a = agents.get(c["agent_id"])
    s = db.one("SELECT name FROM staff WHERE sip_username=?", (ext,))
    who = s["name"] if s else "esa persona"
    _add(c["id"], "system", f"{who} no contestó ({status or 'sin respuesta'}); vuelve a la ext {back}", back)
    _add(c["id"], a["id"] if a else "reception", f"{who} no ha podido contestar ahora. ¿Quieres que te devuelva la llamada en cuanto pueda?", back)
    db.execute("UPDATE calls SET outcome=NULL WHERE id=?", (c["id"],))
    events.emit("call.transfer_failed", details={"call": c["id"], "to": who, "status": status}, outcome="warning")
    return back


def _requested_unavailable(text: str, exts: List[Dict[str, Any]], own_dep: str) -> Optional[str]:
    """Si el llamante nombra un departamento que está en pausa o sin agente, devuelve su código."""
    off = {e["department"] for e in exts if not e["available"]}
    if not off:
        return None
    for w in re.findall(r"[\wáéíóúñ]+", text.lower()):
        code = agents.resolve_department(w) if len(w) > 2 else None
        if code and code in off and code != own_dep:
            return code
    return None


def handoff_greeting(b: Dict[str, Any], dep_name: str, summary: str) -> str:
    return (f"Hola, soy {b['name']}, {b['position'].lower()} de {brand.name()}. "
            f"Ya me han pasado tu consulta: {summary[:220].rstrip('.')}. Vamos a ello.")


def transfer(call_id: str, extension: str, summary: str, by: str = "owner") -> Dict[str, Any]:
    c = _call(call_id)
    dest = next((e for e in extensions() if e["extension"] == extension), None)
    if not dest:
        raise ValueError("Extensión inexistente")
    if not dest["available"]:
        events.emit("call.transfer_failed", details={"call": call_id, "to": extension}, outcome="warning")
        raise RuntimeError(f"La extensión {extension} no está disponible")
    c["transfers"].append({"ts": time.time(), "from": c["extension"], "to": extension, "by": by, "summary": summary})
    ctx = ((c["context"] or "") + "\n" + summary).strip()
    nxt = extension if c["mode"] == "SIP" else None
    db.execute("UPDATE calls SET extension=?, agent_id=?, transfers=?, context=?, next_ext=?, outcome='TRANSFERRED' WHERE id=?",
               (extension, dest["agent_id"], db.jdump(c["transfers"]), ctx[-2000:], nxt, call_id))
    agents.refresh_idle(c["agent_id"])
    agents.set_status(dest["agent_id"], "ON_CALL", f"En llamada {call_id} (transferida)")
    if c["mode"] == "SIP":  # el compañero saluda (con el contexto) en cuanto la llamada llega a su extensión
        b = agents.get(dest["agent_id"])
        _add(call_id, b["id"], handoff_greeting(b, dest["name"], summary), extension)
    prewarm(agents.get(dest["agent_id"]), c.get("mode") or "VOICE")
    events.emit("call.transferred", actor=by, agent=dest["agent_id"], department=dest["department"],
                details={"call": call_id, "from": c["extension"], "to": extension, "summary": summary[:200]})
    return _call(call_id)


def transfer_owner(call_id: str, summary: str) -> str:
    """Pasa la llamada a una persona (softphone del propietario). En SIP la ruta real la hace Asterisk."""
    c = _call(call_id)
    c["transfers"].append({"ts": time.time(), "from": c["extension"], "to": "0", "by": c["agent_id"], "summary": summary, "human": True})
    db.execute("UPDATE calls SET transfers=?, context=?, next_ext=?, outcome='HUMAN' WHERE id=?",
               (db.jdump(c["transfers"]), ((c["context"] or "") + "\n" + summary)[-2000:], "0" if c["mode"] == "SIP" else None, call_id))
    events.emit("call.transferred", details={"call": call_id, "from": c["extension"], "to": "persona", "human": True})
    return "0"


def end(call_id: str, reason: str = "Colgada") -> Dict[str, Any]:
    c = _call(call_id)
    if c["mode"] == "VOICE":  # al colgar se deja de escuchar y de hablar
        t = _hf.pop(call_id, None)
        try:
            cur = asyncio.current_task()
        except RuntimeError:
            cur = None
        if t and t is not cur and not t.done():
            t.cancel()
        voice.cancel_recording()
        voice.stop_speaking()
    if c["status"] in ("ACTIVE", "QUEUED"):
        callers = sum(1 for x in c["transcript"] if x["who"] == "caller")
        outcome = c["outcome"] or ("RESOLVED" if callers else "ABANDONED")
        if c["status"] == "QUEUED":
            outcome = "ABANDONED"
        db.execute("UPDATE calls SET status='ENDED', ended_at=?, outcome=? WHERE id=?", (time.time(), outcome, call_id))
        agents.refresh_idle(c["agent_id"])
        dur = round(time.time() - c["started_at"])
        events.emit("call.ended", agent=c["agent_id"], details={"call": call_id, "reason": reason, "duration_s": dur, "outcome": outcome})
        try:
            _intent_followups(call_id)
        except Exception as e:  # noqa: BLE001
            events.emit("call.followup_error", details={"call": call_id, "error": str(e)[:200]}, outcome="warning")
        if c["transcript"] and db.setting_int("transcript_retention_days"):
            (config.CALLS_DIR / f"{call_id}.txt").write_text(
                "\n".join(f"[{x['ext']}] {x['who']}: {x['text']}" for x in c["transcript"]), encoding="utf-8")
        try:
            asyncio.get_running_loop().create_task(summarize(call_id))
        except RuntimeError:
            pass
    return _call(call_id)


def _intent_followups(call_id: str) -> List[str]:
    """Varias necesidades en una llamada: cada una que no se haya atendido (transferencia, brief o tarea)
    se convierte en una tarea de seguimiento para su departamento, para no hacer repetir nada al cliente."""
    c = _call(call_id)
    callers = [x["text"] for x in c["transcript"] if x["who"] == "caller"]
    intents = db.jload(c.get("intents"), []) or []
    if not callers or len(intents) < 2:
        return []
    covered = set(c["metrics"].get("task_deps") or []) | {agents.department_of_ext(t["to"]) for t in c["transfers"]}
    covered.add(agents.department_of_ext(c["extension"]))
    made = []
    for code in intents:
        if code in covered or code == "RECEPTION" or not agents.department(code):
            continue
        try:
            t = engine.create_task(f"Seguimiento de llamada {call_id}: {agents.department(code)['name']}",
                                   f"En la llamada {call_id} ({c['caller_number'] or c['caller']}) el cliente también pidió algo de este "
                                   f"departamento.\n\nContexto: {(c['context'] or '')[-600:]}\n\nLo que dijo: " + " / ".join(callers)[-800:],
                                   creator=c["agent_id"] or "reception", department=code, priority=2)
            made.append(t["id"])
        except (RuntimeError, ValueError):
            pass
    if made:
        events.emit("call.followups", details={"call": call_id, "tasks": made})
    return made


def end_by_uuid(uuid: str, reason: str) -> None:
    c = by_uuid(uuid)
    if c and c["status"] in ("ACTIVE", "QUEUED"):
        end(c["id"], reason)


async def summarize(call_id: str) -> None:
    c = _call(call_id)
    lines = [x for x in c["transcript"] if x["who"] != "system"]
    if not any(x["who"] == "caller" for x in lines):
        db.execute("UPDATE calls SET summary=? WHERE id=?", ("Llamada sin conversación.", call_id))
        return
    conv = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'IA'}: {x['text']}" for x in lines[-30:])
    try:
        out = await llm.chat_json([{"role": "user", "content": "Resume esta llamada en 1-2 frases (motivo, resultado y qué queda pendiente). "
                                    'Responde SOLO JSON {"summary": string}.\n\n' + conv}], temperature=0.1, timeout=60, yield_to_calls_=True)
        summary = str(out.get("summary") or "")[:600]
    except Exception:  # noqa: BLE001
        summary = "Cliente: " + " / ".join(x["text"] for x in lines if x["who"] == "caller")[:400]
    db.execute("UPDATE calls SET summary=? WHERE id=?", (summary, call_id))
    events.emit("call.summarized", details={"call": call_id})
    try:
        await crm.record_call(call_id)
    except Exception as e:  # noqa: BLE001
        events.emit("crm.error", details={"call": call_id, "error": str(e)[:200]}, outcome="warning")
    try:
        from . import notify
        await notify.appointment_from_call(call_id)
        notify.call_summary_mail(call_id)
    except Exception as e:  # noqa: BLE001
        events.emit("mail.error", details={"call": call_id, "error": str(e)[:200]}, outcome="warning")


# ---------------- Devoluciones de llamada ----------------
CB_FROM_TASK = {"PENDING": "ASSIGNED", "ASSIGNED": "ASSIGNED", "IN_PROGRESS": "IN_PROGRESS", "REVIEW": "IN_PROGRESS", "WAITING": "IN_PROGRESS",
                "COMPLETED": "COMPLETED", "FAILED": "FAILED", "CANCELLED": "FAILED"}


def add_callback(call_id: str, task_id: Optional[str], department: str, reason: str, priority: int = 2) -> int:
    c = _call(call_id)
    now = time.time()
    cur = db.execute("INSERT INTO callbacks(call_id,task_id,department,caller_number,caller_name,reason,priority,status,created_at,updated_at) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?)", (call_id, task_id, department, c["caller_number"], c["caller_name"] or c["caller"],
                                                    reason[:800], priority, "REQUESTED", now, now))
    dep = agents.department(department)
    if dep and dep["manager_id"]:
        try:
            engine.send_message("reception", dep["manager_id"], "REQUEST", f"Devolver llamada a {c['caller_number'] or c['caller']}: {reason[:300]}",
                                task_id=task_id, department=department, subject="Devolución de llamada", priority=priority)
        except RuntimeError:
            pass
    events.emit("callback.requested", task_id=task_id, department=department, details={"call": call_id})
    return cur.lastrowid


def sync_callbacks() -> int:
    n = 0
    for cb in db.query("SELECT cb.id, cb.status, t.status AS tstatus FROM callbacks cb JOIN tasks t ON t.id=cb.task_id WHERE cb.status NOT IN ('COMPLETED','FAILED')"):
        new = CB_FROM_TASK.get(cb["tstatus"])
        if new and new != cb["status"]:
            db.execute("UPDATE callbacks SET status=?, updated_at=? WHERE id=?", (new, time.time(), cb["id"]))
            n += 1
    return n


def purge_old() -> int:
    """Retención: borra grabaciones y transcripciones antiguas según los ajustes."""
    n = 0
    rec_days = db.setting_int("recording_retention_days")
    tr_days = db.setting_int("transcript_retention_days")
    now = time.time()
    for f in config.RECORDINGS_DIR.glob("*.wav"):
        if rec_days and now - f.stat().st_mtime > rec_days * 86400:
            f.unlink()
            n += 1
    if tr_days:
        old = db.query("SELECT id FROM calls WHERE ended_at IS NOT NULL AND ended_at<? AND transcript!='[]'", (now - tr_days * 86400,))
        for r in old:
            db.execute("UPDATE calls SET transcript='[]' WHERE id=?", (r["id"],))
            p = config.CALLS_DIR / f"{r['id']}.txt"
            if p.exists():
                p.unlink()
            n += 1
    return n


# ---------------- Manos libres (llamadas desde la app con el micrófono del Mac) ----------------
_hf: Dict[str, Any] = {}


def _hf_state(call_id: str, state: str, detail: str = "") -> None:
    set_metric(call_id, "hf_state", state)
    events.emit("call.handsfree", details=detail or state, data={"call_id": call_id, "state": state, "detail": detail})


def handsfree(call_id: str, on: bool) -> Dict[str, Any]:
    """Conversación natural: escucha sola, responde y vuelve a escuchar (sin pulsar nada).
    No escucha mientras la IA habla, para no oírse a sí misma por los altavoces."""
    c = _call(call_id)
    if c["mode"] != "VOICE":
        raise ValueError("El modo manos libres es para llamadas desde la app con micrófono")
    t = _hf.get(call_id)
    if on and (t is None or t.done()) and c["status"] == "ACTIVE":
        _hf[call_id] = asyncio.get_event_loop().create_task(_hf_loop(call_id))
    if not on:
        if t and not t.done():
            t.cancel()
        voice.cancel_recording()
        _hf_state(call_id, "paused", "Escucha en pausa")
    set_metric(call_id, "handsfree", bool(on))
    return {"handsfree": bool(on)}


_UNFINISHED_END = ("y", "e", "o", "u", "pero", "que", "es que", "porque", "con", "de", "del", "para", "por", "a", "en", "un", "una",
                   "el", "la", "los", "las", "mi", "mis", "tu", "si", "como", "cuando", "donde", "pues", "entonces", "también", "me", "te")


def _is_unfinished(text: str) -> bool:
    """True si la frase parece cortada a mitad (acaba en coma, puntos suspensivos o en una palabra de enlace)."""
    t = text.strip()
    if not t:
        return False
    if t[-1] in ",;:" or t.endswith("..."):
        return True
    if t[-1] in ".!?¡¿":
        return False
    last = t.lower().rstrip(" .,;:").split()[-1] if t.split() else ""
    return last in _UNFINISHED_END


async def _hf_loop(call_id: str) -> None:
    silent = 0
    try:
        while True:
            c = _call(call_id)
            if c["status"] != "ACTIVE" or db.setting_int("emergency_stop"):
                break
            if voice.speaking():
                _hf_state(call_id, "speaking", "Hablando")
                await asyncio.to_thread(voice.wait_speaking)
                await asyncio.sleep(0.1)  # deja que se apague el eco de los altavoces
                continue
            _hf_state(call_id, "listening", "Te escucho…")
            try:
                path = await asyncio.to_thread(voice.record, 30.0, 0.7, config.CALLS_DIR, 7.0)
            except TimeoutError:
                silent += 1
                if silent == 3:
                    a = agents.get(_call(call_id)["agent_id"])
                    _add(call_id, a["id"], "¿Sigues ahí?", c["extension"])
                    voice.speak_sequence([("¿Sigues ahí?", voice_spec(a))])
                elif silent >= 6:
                    a = agents.get(_call(call_id)["agent_id"])
                    bye = "Como no te oigo, voy a colgar. Llámanos cuando quieras. ¡Hasta luego!"
                    _add(call_id, a["id"], bye, c["extension"])
                    voice.speak_sequence([(bye, voice_spec(a))])
                    await asyncio.sleep(0.5)
                    await asyncio.to_thread(voice.wait_speaking)
                    end(call_id, "Sin respuesta del llamante")
                    break
                continue
            except RuntimeError as e:  # sin micrófono (p. ej. el iPhone se desconectó): se reintenta solo
                _hf_state(call_id, "nomic", str(e))
                await asyncio.sleep(3)
                continue
            if not _hf.get(call_id) or _call(call_id)["status"] != "ACTIVE":
                break
            silent = 0
            _hf_state(call_id, "thinking", "Pensando…")
            stt = await asyncio.to_thread(voice.transcribe, path)
            if not (stt.get("text") or "").strip():
                continue
            text = stt["text"].strip()
            # Si la frase queda a medias («…y», «…pero», «…que», sin punto), se sigue escuchando un poco más y se unen:
            # así no hay que repetir lo que se decía después de una pausa para pensar.
            for _ in range(2):
                if not _is_unfinished(text):
                    break
                try:
                    _hf_state(call_id, "listening", "Te escucho…")
                    p2 = await asyncio.to_thread(voice.record, 20.0, 1.2, config.CALLS_DIR, 2.5)
                except (TimeoutError, RuntimeError):
                    break
                more = (await asyncio.to_thread(voice.transcribe, p2)).get("text", "").strip()
                if not more:
                    break
                text = f"{text} {more}".strip()
            res = await say(call_id, text)
            if res.get("end"):
                await asyncio.sleep(0.5)
                await asyncio.to_thread(voice.wait_speaking)
                end(call_id, "Finalizada por el agente")
                break
    except asyncio.CancelledError:
        pass
    except Exception as e:  # noqa: BLE001
        events.emit("call.handsfree_error", details={"call": call_id, "error": str(e)[:200]}, outcome="warning")
    finally:
        _hf.pop(call_id, None)
        _hf_state(call_id, "stopped", "")


async def voice_turn(call_id: str) -> Dict[str, Any]:
    """Un turno de voz con el micrófono del Mac: grabar → transcribir → IA → hablar."""
    path = await asyncio.to_thread(voice.record)
    stt = await asyncio.to_thread(voice.transcribe, path)
    if not stt["text"]:
        return {**_call(call_id), "reply": None, "stt": stt}
    res = await say(call_id, stt["text"])
    res["stt"] = stt
    return res
