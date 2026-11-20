"""Lógica de conversación telefónica común a las llamadas reales (Asterisk/SIP) y a las de la app.

Cada llamada tiene su propio registro, contexto, historial, agente, estado, transferencias y resultado:
no se comparte nada entre llamadas.
"""
import asyncio
import re
import time
from typing import Any, Dict, List, Optional

from . import agents, config, db, engine, events, knowledge, llm, voice

GREETING = "Hola, soy {name}, asistente de inteligencia artificial de Island Crew, del área de {dep}. ¿En qué puedo ayudarte?"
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
    g = GREETING.format(name=a["name"], dep=dep_name)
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
    _add(cid, a["id"], _greeting(a, ext["name"]), ext["extension"])
    events.emit("call.started", actor=caller, agent=a["id"], department=ext["department"],
                details={"call": cid, "ext": ext["extension"], "mode": mode, "from": number})
    return _call(cid)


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
        voice.speak(c["transcript"][-1]["text"], ext["voice"])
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
        return "Island Crew"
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
async def say(call_id: str, text: str) -> Dict[str, Any]:
    c = _call(call_id)
    if c["status"] != "ACTIVE":
        raise ValueError("La llamada ya ha terminado")
    if db.setting_int("emergency_stop"):
        end(call_id, "Parada de emergencia")
        raise RuntimeError("Parada de emergencia activa")
    a = agents.get(c["agent_id"])
    _add(call_id, "caller", text, c["extension"])
    c = _call(call_id)  # incluye ya lo que acaba de decir el llamante
    exts = extensions()
    deps = ", ".join(f"{e['department']} ({e['name']}, ext {e['extension']}{'' if e['available'] else ', NO disponible'})"
                     for e in exts if e["extension"] != c["extension"])
    ctx = c["context"] or ""
    docs = knowledge.search(text, department=a["department"], limit=2) if agents.can_use(a, "buscar_conocimiento") else []
    doc_txt = "\n".join(f"[Fuente: {d['title']}] {d['text'][:600]}" for d in docs)
    done = [f"transferencia {t['from']}→{t['to']}" for t in c["transfers"]] + ([f"tarea {c['task_id']} creada"] if c["task_id"] else [])
    history = "\n".join(f"{'Cliente' if x['who'] == 'caller' else ('Sistema' if x['who'] == 'system' else 'Tú')}: {x['text']}"
                        for x in c["transcript"][-14:])
    prompt = (f"Atiendes una llamada telefónica en la extensión {c['extension']}. Eres una IA y nunca lo ocultas. "
              "Habla natural y breve (máximo 2 frases), en el idioma del cliente. No digas que has hecho nada que no esté en "
              f"«acciones realizadas». Si no sabes algo, admítelo y ofrece transferir, dejar un mensaje o que le devuelvan la llamada.\n"
              + (f"Contexto recibido en la transferencia (no vuelvas a preguntarlo): {ctx}\n" if ctx else "")
              + f"Acciones realizadas: {', '.join(done) or 'ninguna'}.\n"
              + (f"Información autorizada de la empresa:\n{doc_txt}\n" if doc_txt else "")
              + f"Departamentos para transferir: {deps}. Para hablar con una persona del equipo usa transfer_to=\"OWNER\".\n"
              f"Conversación:\n{history}\n\n"
              'Responde SOLO JSON: {"reply": "lo que dices", "language": "es|en|de|it|fr…", "urgency": "low|normal|high", '
              '"transfer_to": "CÓDIGO, OWNER o null", "summary_for_transfer": "quién llama, motivo, datos recogidos y qué queda pendiente", '
              '"create_task": {"title": string, "description": string, "callback": true|false} o null, "end_call": true|false}. '
              "Transfiere solo si otro departamento es claramente el responsable.")
    t0 = time.time()
    try:
        out = await asyncio.wait_for(llm.chat_json([{"role": "system", "content": agents.system_prompt(a)},
                                                    {"role": "user", "content": prompt}], model=a["model"], temperature=0.3),
                                     timeout=45)
    except Exception as e:  # noqa: BLE001 — nunca dejar la llamada colgada en silencio
        reply = "Disculpa, ahora mismo tengo un problema técnico. He tomado nota de tu mensaje y te devolveremos la llamada lo antes posible."
        t = engine.create_task(f"Devolver llamada {call_id}", f"Llamada a ext {c['extension']} de {c['caller_number'] or c['caller']}. Dijo: {text}",
                               creator=a["id"], department=a["department"], priority=2)
        db.execute("UPDATE calls SET task_id=?, outcome='FAILED' WHERE id=?", (t["id"], call_id))
        add_callback(call_id, t["id"], a["department"], f"Fallo técnico durante la llamada: {text[:200]}", 2)
        _add(call_id, a["id"], reply, c["extension"])
        events.emit("call.fallback", agent=a["id"], details={"call": call_id, "error": str(e)}, outcome="warning")
        return {**_call(call_id), "reply": reply, "transferred": False, "next": None, "end": False}
    set_metric(call_id, "llm_ms", round((time.time() - t0) * 1000))
    reply = str(out.get("reply") or "").strip() or "¿Podrías repetirlo, por favor?"
    lang = str(out.get("language") or "")[:5] or None
    urg = out.get("urgency") if out.get("urgency") in ("low", "normal", "high") else None
    db.execute("UPDATE calls SET language=COALESCE(?,language), urgency=COALESCE(?,urgency) WHERE id=?", (lang, urg, call_id))
    transferred, nxt = False, None
    tgt = str(out.get("transfer_to") or "").strip()
    summary = str(out.get("summary_for_transfer") or text)
    if tgt.upper() == "OWNER" and agents.can_use(a, "transferir_llamada"):
        _add(call_id, a["id"], reply, c["extension"])
        nxt = transfer_owner(call_id, summary)
        transferred = True
    elif tgt and tgt.lower() != "null":
        code = agents.resolve_department(tgt)
        if code and code != a["department"] and agents.can_use(a, "transferir_llamada"):
            dest = next((e for e in exts if e["department"] == code), None)
            if dest and dest["available"]:
                _add(call_id, a["id"], reply, c["extension"])
                transfer(call_id, dest["extension"], summary, by=a["id"])
                transferred, nxt = True, dest["extension"]
                if c["mode"] != "SIP":  # en la app el compañero contesta enseguida; en SIP lo hace al llegar la llamada
                    b = agents.get(dest["agent_id"])
                    _add(call_id, b["id"], handoff_greeting(b, dest["name"], summary), dest["extension"])
                    a = b
            else:
                reply += " Ese departamento no está disponible ahora mismo; dejo tu mensaje para que te devuelvan la llamada."
                t = engine.create_task(f"Devolver llamada {call_id}", f"Petición para {code}: {summary}", creator=a["id"], department=code, priority=2)
                db.execute("UPDATE calls SET task_id=?, outcome='MESSAGE' WHERE id=?", (t["id"], call_id))
                add_callback(call_id, t["id"], code, summary, 2)
                _add(call_id, a["id"], reply, c["extension"])
        else:
            _add(call_id, a["id"], reply, c["extension"])
    else:
        _add(call_id, a["id"], reply, c["extension"])
    ct = out.get("create_task")
    if isinstance(ct, dict) and ct.get("title"):
        try:
            t = engine.create_task(str(ct["title"])[:150], f"{ct.get('description', '')}\n\nOrigen: llamada {call_id} ({c['caller_number'] or c['caller']})",
                                   creator=a["id"], department=a["department"], priority=1 if urg == "high" else 2)
            db.execute("UPDATE calls SET task_id=?, outcome=COALESCE(outcome,'MESSAGE') WHERE id=?", (t["id"], call_id))
            if ct.get("callback"):
                add_callback(call_id, t["id"], a["department"], str(ct.get("description") or ct["title"]), 1 if urg == "high" else 2)
        except (RuntimeError, ValueError):
            pass
    c = _call(call_id)
    if c["mode"] == "VOICE" and voice.tts_available():
        voice.speak(reply, a["voice"])
    end_call = out.get("end_call") is True and not transferred
    if end_call and c["mode"] != "SIP":
        end(call_id, "Finalizada por el agente")
    return {**_call(call_id), "reply": reply, "transferred": transferred, "next": nxt, "end": end_call}


def handoff_greeting(b: Dict[str, Any], dep_name: str, summary: str) -> str:
    return (f"Hola, soy {b['name']}, asistente de inteligencia artificial de {dep_name}. "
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
    if c["status"] in ("ACTIVE", "QUEUED"):
        callers = sum(1 for x in c["transcript"] if x["who"] == "caller")
        outcome = c["outcome"] or ("RESOLVED" if callers else "ABANDONED")
        if c["status"] == "QUEUED":
            outcome = "ABANDONED"
        db.execute("UPDATE calls SET status='ENDED', ended_at=?, outcome=? WHERE id=?", (time.time(), outcome, call_id))
        agents.refresh_idle(c["agent_id"])
        dur = round(time.time() - c["started_at"])
        events.emit("call.ended", agent=c["agent_id"], details={"call": call_id, "reason": reason, "duration_s": dur, "outcome": outcome})
        if c["transcript"] and db.setting_int("transcript_retention_days"):
            (config.CALLS_DIR / f"{call_id}.txt").write_text(
                "\n".join(f"[{x['ext']}] {x['who']}: {x['text']}" for x in c["transcript"]), encoding="utf-8")
        try:
            asyncio.get_running_loop().create_task(summarize(call_id))
        except RuntimeError:
            pass
    return _call(call_id)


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
                                    'Responde SOLO JSON {"summary": string}.\n\n' + conv}], temperature=0.1, timeout=60)
        summary = str(out.get("summary") or "")[:600]
    except Exception:  # noqa: BLE001
        summary = "Cliente: " + " / ".join(x["text"] for x in lines if x["who"] == "caller")[:400]
    db.execute("UPDATE calls SET summary=? WHERE id=?", (summary, call_id))
    events.emit("call.summarized", details={"call": call_id})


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


async def voice_turn(call_id: str) -> Dict[str, Any]:
    """Un turno de voz con el micrófono del Mac: grabar → transcribir → IA → hablar."""
    path = await asyncio.to_thread(voice.record)
    stt = await asyncio.to_thread(voice.transcribe, path)
    if not stt["text"]:
        return {**_call(call_id), "reply": None, "stt": stt}
    res = await say(call_id, stt["text"])
    res["stt"] = stt
    return res
