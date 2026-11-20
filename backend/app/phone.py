"""Centralita: extensiones internas, llamadas con IA, transferencias con contexto y registro.

Las llamadas internas se hacen desde la propia aplicación (micrófono del Mac o texto).
El conector SIP/Asterisk es un módulo separado y opcional (ver docs/TELEFONIA.md).
"""
import asyncio
import time
from typing import Any, Dict, List, Optional

from . import agents, config, db, engine, events, llm, voice

GREETING = "Hola, gracias por llamar a Island Crew. Soy {name}, de {dep}. ¿En qué puedo ayudarte?"


def _call(call_id: str) -> Dict[str, Any]:
    c = db.one("SELECT * FROM calls WHERE id=?", (call_id,))
    if not c:
        raise KeyError("Llamada no encontrada")
    c["transcript"] = db.jload(c["transcript"], [])
    c["transfers"] = db.jload(c["transfers"], [])
    return c


def extensions() -> List[Dict[str, Any]]:
    out = []
    for d in agents.departments():
        mgr = agents.get(d["manager_id"]) if d["manager_id"] else None
        active = db.one("SELECT id FROM calls WHERE extension=? AND status='ACTIVE'", (d["extension"],))
        out.append({"extension": d["extension"], "department": d["code"], "name": d["name"], "emoji": d["emoji"],
                    "agent_id": mgr["id"] if mgr else None, "agent_name": mgr["name"] if mgr else None,
                    "voice": mgr["voice"] if mgr else None,
                    "available": bool(mgr and agents.available(mgr)) and not d["paused"],
                    "current_call": active["id"] if active else None})
    return out


def _add(call_id: str, who: str, text: str, ext: str) -> None:
    c = _call(call_id)
    c["transcript"].append({"ts": time.time(), "who": who, "text": text, "ext": ext})
    db.execute("UPDATE calls SET transcript=? WHERE id=?", (db.jdump(c["transcript"]), call_id))
    events.emit("call.utterance", data={"call_id": call_id, "who": who, "text": text, "ext": ext})


def start(extension: str, caller: str = "Propietario", mode: str = "TEXT") -> Dict[str, Any]:
    if not db.setting_int("calls_enabled") or db.setting_int("emergency_stop"):
        raise RuntimeError("Las llamadas IA están desactivadas (parada de emergencia o Seguridad)")
    ext = next((e for e in extensions() if e["extension"] == extension), None)
    if not ext:
        raise ValueError("Extensión inexistente")
    if not ext["available"]:
        raise RuntimeError(f"La extensión {extension} no está disponible ahora")
    cid = db.next_id("CALL")
    db.execute("INSERT INTO calls(id,caller,extension,agent_id,status,started_at,mode) VALUES(?,?,?,?,?,?,?)",
               (cid, caller, extension, ext["agent_id"], "ACTIVE", time.time(), mode))
    a = agents.get(ext["agent_id"])
    agents.set_status(a["id"], "ON_CALL", f"En llamada {cid}")
    greet = GREETING.format(name=a["name"], dep=ext["name"])
    _add(cid, a["id"], greet, extension)
    events.emit("call.started", actor=caller, agent=a["id"], department=ext["department"], details={"call": cid, "ext": extension})
    if mode == "VOICE" and voice.tts_available():
        voice.speak(greet, a["voice"])
    return _call(cid)


async def say(call_id: str, text: str) -> Dict[str, Any]:
    c = _call(call_id)
    if c["status"] != "ACTIVE":
        raise ValueError("La llamada ya ha terminado")
    if db.setting_int("emergency_stop"):
        end(call_id, "Parada de emergencia")
        raise RuntimeError("Parada de emergencia activa")
    a = agents.get(c["agent_id"])
    _add(call_id, "caller", text, c["extension"])
    deps = ", ".join(f"{e['department']} ({e['name']}, ext {e['extension']})" for e in extensions() if e["extension"] != c["extension"])
    ctx = c["context"] or ""
    history = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'Agente'}: {x['text']}" for x in c["transcript"][-12:]) + f"\nCliente: {text}"
    prompt = (f"Estás atendiendo una llamada telefónica (extensión {c['extension']}). Respuestas breves y naturales, "
              "como al teléfono (máximo 2-3 frases), en el idioma del cliente.\n"
              + (f"Contexto que te ha pasado el compañero que transfirió la llamada: {ctx}\nNo vuelvas a pedir lo que ya sabes.\n" if ctx else "")
              + f"Departamentos a los que puedes transferir: {deps}.\nConversación:\n{history}\n\n"
              'Responde SOLO JSON: {"reply": "lo que dices", "transfer_to": "CÓDIGO o null", '
              '"summary_for_transfer": "resumen para el compañero o null", '
              '"create_task": {"title": string, "description": string} o null, "end_call": true|false}. '
              "Transfiere solo si otro departamento es claramente el responsable. Si no puedes resolverlo ahora, crea una tarea.")
    try:
        out = await asyncio.wait_for(llm.chat_json([{"role": "system", "content": agents.system_prompt(a)},
                                                    {"role": "user", "content": prompt}], model=a["model"], temperature=0.3),
                                     timeout=60)
    except Exception as e:  # noqa: BLE001 — fallback: nunca dejar la llamada colgada en silencio
        reply = "Disculpa, estoy teniendo un problema técnico. He tomado nota de tu mensaje y te contactaremos lo antes posible."
        t = engine.create_task(f"Mensaje de llamada {call_id}", f"Llamada a ext {c['extension']}. El cliente dijo: {text}",
                               creator=a["id"], department=a["department"], priority=2)
        db.execute("UPDATE calls SET task_id=? WHERE id=?", (t["id"], call_id))
        _add(call_id, a["id"], reply, c["extension"])
        events.emit("call.fallback", agent=a["id"], details={"call": call_id, "error": str(e)}, outcome="warning")
        return {**_call(call_id), "reply": reply, "transferred": False}

    reply = str(out.get("reply") or "").strip() or "¿Podrías repetirlo, por favor?"
    transferred = False
    tgt = out.get("transfer_to")
    code = agents.resolve_department(str(tgt)) if tgt and str(tgt).lower() != "null" else None
    if code and code != a["department"] and agents.can_use(a, "transferir_llamada"):
        dest = next((e for e in extensions() if e["department"] == code), None)
        if dest and dest["available"]:
            summary = str(out.get("summary_for_transfer") or text)
            _add(call_id, a["id"], reply, c["extension"])
            transferred = True
            transfer(call_id, dest["extension"], summary, by=a["id"])
            b = agents.get(dest["agent_id"])
            reply = f"Hola, soy {b['name']} de {dest['name']}. Ya me han contado que {summary[:200].rstrip('.')}. Vamos a ello."
            _add(call_id, b["id"], reply, dest["extension"])
            a = b
        else:
            reply += " Ahora mismo ese departamento no está disponible; dejo tu mensaje para que te contacten."
            engine.create_task(f"Devolver llamada {call_id}", f"Petición: {text}", creator=a["id"], department=code, priority=2)
            _add(call_id, a["id"], reply, c["extension"])
    else:
        _add(call_id, a["id"], reply, c["extension"])
    ct = out.get("create_task")
    if isinstance(ct, dict) and ct.get("title"):
        try:
            t = engine.create_task(str(ct["title"])[:150], f"{ct.get('description', '')}\n\nOrigen: llamada {call_id}",
                                   creator=a["id"], department=a["department"], priority=2)
            db.execute("UPDATE calls SET task_id=? WHERE id=?", (t["id"], call_id))
        except (RuntimeError, ValueError):
            pass
    c = _call(call_id)
    if c["mode"] == "VOICE" and voice.tts_available():
        voice.speak(reply, a["voice"])
    if out.get("end_call") is True:
        end(call_id, "Finalizada por el agente")
    return {**_call(call_id), "reply": reply, "transferred": transferred}


def transfer(call_id: str, extension: str, summary: str, by: str = "owner") -> Dict[str, Any]:
    c = _call(call_id)
    dest = next((e for e in extensions() if e["extension"] == extension), None)
    if not dest:
        raise ValueError("Extensión inexistente")
    c["transfers"].append({"ts": time.time(), "from": c["extension"], "to": extension, "by": by, "summary": summary})
    ctx = ((c["context"] or "") + "\n" + summary).strip()
    db.execute("UPDATE calls SET extension=?, agent_id=?, transfers=?, context=? WHERE id=?",
               (extension, dest["agent_id"], db.jdump(c["transfers"]), ctx[-2000:], call_id))
    agents.refresh_idle(c["agent_id"])
    agents.set_status(dest["agent_id"], "ON_CALL", f"En llamada {call_id} (transferida)")
    events.emit("call.transferred", actor=by, agent=dest["agent_id"], department=dest["department"],
                details={"call": call_id, "from": c["extension"], "to": extension, "summary": summary[:200]})
    return _call(call_id)


def end(call_id: str, reason: str = "Colgada") -> Dict[str, Any]:
    c = _call(call_id)
    if c["status"] == "ACTIVE":
        db.execute("UPDATE calls SET status='ENDED', ended_at=? WHERE id=?", (time.time(), call_id))
        agents.refresh_idle(c["agent_id"])
        dur = round(time.time() - c["started_at"])
        events.emit("call.ended", agent=c["agent_id"], details={"call": call_id, "reason": reason, "duration_s": dur})
        (config.CALLS_DIR / f"{call_id}.txt").write_text(
            "\n".join(f"[{x['ext']}] {x['who']}: {x['text']}" for x in c["transcript"]), encoding="utf-8")
    return _call(call_id)


async def voice_turn(call_id: str) -> Dict[str, Any]:
    """Un turno de voz completo: grabar → transcribir → IA → hablar."""
    path = await asyncio.to_thread(voice.record)
    stt = await asyncio.to_thread(voice.transcribe, path)
    if not stt["text"]:
        return {**_call(call_id), "reply": None, "stt": stt}
    res = await say(call_id, stt["text"])
    res["stt"] = stt
    return res
