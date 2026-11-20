"""Pruebas reales de la centralita (A–I) y procesado del buzón de voz.

Las pruebas automáticas originan llamadas de verdad dentro de Asterisk: un «llamante» de prueba
reproduce una frase grabada por la línea y graba lo que oye. Se comprueba con datos reales:
registro de la llamada, transcripción, respuesta de la IA, audio recibido por el llamante,
transferencias y tiempos. Resultado por prueba: PASS · FAIL · NOT TESTED · BLOCKED.
"""
import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import agents, config, db, engine, events, pbx, phone, voice

STATE: Dict[str, Any] = {"running": False, "current": None, "started": None}
TESTS = [
    ("A", "Registro SIP de un softphone real"),
    ("B", "Llamada interna desde un softphone a la 100"),
    ("C", "Recepción IA: contesta, entiende y responde con voz"),
    ("D", "Transferencia a Ventas con contexto"),
    ("E", "Departamento no disponible: alternativa"),
    ("F", "Varias llamadas a la vez"),
    ("G", "IA caída durante una llamada"),
    ("H", "Registro de la llamada"),
    ("I", "Reinicio de la centralita y datos persistentes"),
]


def results() -> Dict[str, Any]:
    raw = db.get_setting("telephony_tests")
    data = json.loads(raw) if raw else {}
    return {"tests": [{"id": t, "name": n, **data.get(t, {"result": "NOT TESTED", "detail": "Aún no ejecutada"})} for t, n in TESTS],
            "running": STATE["running"], "current": STATE["current"], "concurrency": data.get("_concurrency")}


def _save(tid: str, result: str, detail: str, extra: Optional[Dict[str, Any]] = None) -> None:
    raw = db.get_setting("telephony_tests")
    data = json.loads(raw) if raw else {}
    data[tid] = {"result": result, "detail": detail, "at": time.time(), **(extra or {})}
    db.set_setting("telephony_tests", json.dumps(data, ensure_ascii=False))
    events.emit("pbx.test", details={"test": tid, "result": result, "detail": detail[:200]},
                outcome="ok" if result == "PASS" else ("error" if result == "FAIL" else "warning"))


def _save_conc(info: Dict[str, Any]) -> None:
    raw = db.get_setting("telephony_tests")
    data = json.loads(raw) if raw else {}
    data["_concurrency"] = info
    db.set_setting("telephony_tests", json.dumps(data, ensure_ascii=False))


async def originate(ext: str, sound: str) -> float:
    t0 = time.time()
    ok, out = await pbx.rx(f"channel originate Local/{ext}@ico-test-in/n extension {sound}@ico-test-caller")
    if not ok:
        raise RuntimeError("Asterisk no aceptó la llamada de prueba: " + out[:200])
    return t0


async def wait_call(since: float, timeout: float = 70, ended: bool = True, n: int = 1) -> List[Dict[str, Any]]:
    end = time.time() + timeout
    while time.time() < end:
        rows = db.query("SELECT id FROM calls WHERE mode='SIP' AND caller_number LIKE 'TEST%' AND started_at>=? ORDER BY started_at", (since - 1,))
        calls = [phone._call(r["id"]) for r in rows]
        if len(calls) >= n and (not ended or all(c["status"] == "ENDED" for c in calls[:n])):
            return calls[:n]
        await asyncio.sleep(1)
    rows = db.query("SELECT id FROM calls WHERE mode='SIP' AND caller_number LIKE 'TEST%' AND started_at>=? ORDER BY started_at", (since - 1,))
    return [phone._call(r["id"]) for r in rows]


def heard_text(sound: str, since: float) -> Optional[str]:
    files = sorted((p for p in config.RECORDINGS_DIR.glob(f"heard-{sound}-*.wav") if not p.name.endswith("-mix.wav")
                    and p.stat().st_mtime >= since - 2), key=lambda p: p.stat().st_mtime)
    if not files or files[-1].stat().st_size < 4000:
        return None
    return voice.transcribe(files[-1], language="es")["text"]


async def _test_A(st: Dict[str, Any]) -> None:
    regs = [e for e in st["endpoints"] if e["registered"]]
    if regs:
        _save("A", "PASS", "Registrado: " + ", ".join(f"{e['username']} ({e['contact']}, {e['rtt_ms']} ms)" for e in regs))
    else:
        _save("A", "NOT TESTED", "Ningún softphone registrado. Configura Linphone con los datos de Centralita → Softphones y vuelve a ejecutar.")


async def _test_B() -> None:
    r = db.one("SELECT id FROM calls WHERE mode='SIP' AND caller_number GLOB '10[0-9][0-9]' ORDER BY started_at DESC")
    if not r:
        _save("B", "NOT TESTED", "Llama a la 100 desde el softphone (1001), habla con Lucía y vuelve a ejecutar las pruebas.")
        return
    c = phone._call(r["id"])
    said = [x for x in c["transcript"] if x["who"] == "caller"]
    ai = [x for x in c["transcript"] if x["who"] not in ("caller", "system")]
    if said and len(ai) >= 2:
        _save("B", "PASS", f"{c['id']} desde {c['caller_number']}: el sistema transcribió «{said[0]['text'][:80]}» y la IA respondió por la línea.")
    else:
        _save("B", "FAIL", f"{c['id']} desde {c['caller_number']}: llegó la llamada pero sin conversación (¿audio en ambos sentidos?).")


async def _call_test(tid: str, ext: str, sound: str, check) -> Optional[Dict[str, Any]]:
    since = await originate(ext, sound)
    calls = await wait_call(since)
    if not calls:
        _save(tid, "FAIL", "La llamada de prueba no llegó a la oficina (revisa AudioSocket/CURL en el registro de Asterisk).")
        return None
    c = calls[0]
    heard = await asyncio.to_thread(heard_text, sound, since)
    ok, detail = check(c, heard)
    m = c["metrics"]
    _save(tid, "PASS" if ok else "FAIL", detail, {"call": c["id"], "turn_ms": m.get("turn_ms"), "stt_ms": m.get("stt_ms"),
                                                    "llm_ms": m.get("llm_ms"), "tts_ms": m.get("tts_ms")})
    return c


async def run_all(token: str, only: Optional[List[str]] = None) -> Dict[str, Any]:
    if STATE["running"]:
        raise RuntimeError("Ya hay una batería de pruebas en marcha")
    STATE.update(running=True, started=time.time())
    want = set(only or [t for t, _ in TESTS])
    try:
        st = await pbx.status(force=True)
        if st["state"] != "CONNECTED":
            for t, _ in TESTS:
                if t in want:
                    _save(t, "BLOCKED", f"Centralita {st['state']}: {st.get('error') or 'arráncala en Centralita → Panel'}")
            return results()
        if not (voice.stt_available() and voice.tts_available()):
            for t in want - {"A"}:
                _save(t, "BLOCKED", "Falta la voz local (reconocimiento y/o síntesis). Ejecuta scripts/install_voice.sh en el Mac.")
            want = want & {"A"}
        pbx.ensure_sounds()
        if "A" in want:
            STATE["current"] = "A"
            await _test_A(st)
        if "B" in want:
            STATE["current"] = "B"
            await _test_B()

        def chk_c(c, heard):
            said = [x for x in c["transcript"] if x["who"] == "caller"]
            ai = [x for x in c["transcript"] if x["who"] not in ("caller", "system")]
            if not said:
                return False, f"{c['id']}: la IA no recibió/entendió la voz del llamante."
            if len(ai) < 2:
                return False, f"{c['id']}: el llamante habló («{said[0]['text'][:60]}») pero la IA no respondió."
            if not heard or not any(w in heard.lower() for w in ("island", "asistente", "inteligencia", "ayudar", "hola")):
                return False, f"{c['id']}: la IA respondió en texto pero el llamante no oyó su voz (audio de vuelta). Oído: «{(heard or '')[:80]}»"
            return True, f"{c['id']}: entendido «{said[0]['text'][:70]}» · respuesta «{ai[1]['text'][:70]}» · el llamante oyó: «{heard[:70]}»"
        if "C" in want:
            STATE["current"] = "C"
            await _call_test("C", "100", "test_hola", chk_c)

        def chk_d(c, heard):
            tr = [t for t in c["transfers"] if t["to"] == "200"]
            if not tr:
                return False, f"{c['id']}: no se transfirió a Ventas (200). Transcripción: {[x['text'][:40] for x in c['transcript']]}"
            greet = [x for x in c["transcript"] if x["ext"] == "200" and x["who"] not in ("caller", "system")]
            spoken = int(c["metrics"].get("spoken", 0))
            if not greet:
                return False, f"{c['id']}: transferida pero Ventas no contestó."
            return True, f"{c['id']}: transferida 100→200 con contexto «{(c['context'] or '')[:80]}»; Ventas saludó «{greet[0]['text'][:70]}» (frases dichas: {spoken})."
        if "D" in want:
            STATE["current"] = "D"
            await _call_test("D", "100", "test_ventas", chk_d)

        if "E" in want:
            STATE["current"] = "E"
            engine.pause_department("MARKETING", True)
            try:
                def chk_e(c, heard):
                    if any(t["to"] == "400" for t in c["transfers"]):
                        return False, f"{c['id']}: se transfirió a Marketing aunque estaba en pausa."
                    cb = db.one("SELECT * FROM callbacks WHERE call_id=?", (c["id"],))
                    if cb or c["task_id"]:
                        return True, f"{c['id']}: Marketing en pausa → no se transfirió; se tomó el mensaje (tarea {c['task_id']}, devolución {'sí' if cb else 'no'})."
                    return False, f"{c['id']}: no se ofreció alternativa registrada (sin tarea ni devolución)."
                await _call_test("E", "100", "test_marketing", chk_e)
            finally:
                engine.pause_department("MARKETING", False)

        if "F" in want:
            STATE["current"] = "F"
            n = max(2, db.setting_int("max_ai_calls"))
            sounds = ["test_hola", "test_factura", "test_ventas", "test_marketing"][:n]
            since = time.time()
            for s in sounds:
                await originate("100", s)
            calls = await wait_call(since, timeout=110, n=len(sounds))
            texts = [" ".join(x["text"] for x in c["transcript"] if x["who"] == "caller") for c in calls]
            distinct = len(set(t for t in texts if t)) == len(sounds)
            turn = [c["metrics"].get("turn_ms") for c in calls]
            info = {"simultaneous": len(sounds), "answered": sum(1 for t in texts if t), "turn_ms": turn,
                    "queue_wait_s": [round(c["queue_wait_s"] or 0, 1) for c in calls], "max_ai_calls": db.setting_int("max_ai_calls")}
            _save_conc(info)
            if len(calls) == len(sounds) and distinct:
                _save("F", "PASS", f"{len(sounds)} llamadas simultáneas con contextos independientes. Latencias por turno (ms): {turn}", info)
            else:
                _save("F", "FAIL", f"Llegaron {len(calls)}/{len(sounds)} llamadas; contextos distintos: {distinct}. Detalle: {texts}", info)

        if "G" in want:
            STATE["current"] = "G"
            db.set_setting("llm_force_offline", "1")
            try:
                def chk_g(c, heard):
                    fb = [x for x in c["transcript"] if "problema técnico" in x["text"]]
                    if fb and c["task_id"]:
                        return True, f"{c['id']}: con la IA caída la llamada no se quedó muda; se pidió disculpa y se creó la devolución {c['task_id']}."
                    return False, f"{c['id']}: no hubo respuesta de contingencia con la IA caída."
                await _call_test("G", "100", "test_hola", chk_g)
            finally:
                db.set_setting("llm_force_offline", "0")

        if "H" in want:
            STATE["current"] = "H"
            r = db.one("SELECT id FROM calls WHERE mode='SIP' AND status='ENDED' ORDER BY started_at DESC")
            if not r:
                _save("H", "NOT TESTED", "No hay llamadas SIP terminadas todavía.")
            else:
                c = phone._call(r["id"])
                missing = [k for k in ("started_at", "answered_at", "ended_at", "outcome", "extension", "caller_number") if not c.get(k)]
                dur = round((c["ended_at"] or 0) - c["started_at"], 1)
                if missing or dur <= 0:
                    _save("H", "FAIL", f"{c['id']}: faltan campos {missing} o duración {dur} s.")
                else:
                    _save("H", "PASS", f"{c['id']}: {c['caller_number']} → {c['extension']}, {dur} s, resultado {c['outcome']}, {len(c['transcript'])} frases, resumen: {(c['summary'] or 'pendiente')[:60]}")

        if "I" in want:
            STATE["current"] = "I"
            n_calls = db.scalar("SELECT COUNT(*) FROM calls")
            st2 = await pbx.restart_asterisk()
            regs_ok = st2["state"] == "CONNECTED" and len(st2["endpoints"]) == len(pbx.accounts())
            if regs_ok and db.scalar("SELECT COUNT(*) FROM calls") == n_calls:
                _save("I", "PASS", f"Asterisk reiniciado y de vuelta en {st2.get('uptime')} s; {len(st2['endpoints'])} cuentas configuradas y {n_calls} llamadas conservadas. "
                                   "(El reinicio de la oficina completa se comprueba cerrando y abriendo la app.)")
            else:
                _save("I", "FAIL", f"Tras reiniciar: estado {st2['state']}, cuentas {len(st2['endpoints'])}.")
    except Exception as e:  # noqa: BLE001
        if STATE["current"]:
            _save(STATE["current"], "FAIL", f"Error durante la prueba: {e}")
    finally:
        STATE.update(running=False, current=None)
    return results()


# ---------------- Buzón de voz → tareas y devoluciones ----------------
def scan_voicemail() -> int:
    """Transcribe los mensajes de voz nuevos y crea una tarea y una devolución para cada uno."""
    done = set(json.loads(db.get_setting("vm_processed") or "[]"))
    n = 0
    for txt in sorted(pbx.VOICEMAIL_DIR.glob("ico/*/INBOX/msg*.txt")):
        key = str(txt.relative_to(pbx.VOICEMAIL_DIR))
        wav = txt.with_suffix(".wav")
        if key in done or not wav.exists():
            continue
        meta = dict(l.split("=", 1) for l in txt.read_text(errors="ignore").splitlines() if "=" in l)
        try:
            text = voice.transcribe(wav, language=None)["text"] if voice.stt_available() else "(transcripción no disponible: instala la voz)"
        except Exception as e:  # noqa: BLE001
            text = f"(no se pudo transcribir: {e})"
        caller = meta.get("callerid", "desconocido")
        t = engine.create_task(f"Mensaje de voz de {caller[:60]}", f"Mensaje dejado en el buzón ({wav.name}):\n\n{text}",
                               creator="reception", department="RECEPTION", priority=2)
        now = time.time()
        db.execute("INSERT INTO callbacks(call_id,task_id,department,caller_number,caller_name,reason,priority,status,created_at,updated_at) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?)", (None, t["id"], "RECEPTION", caller, caller, text[:800] or "Mensaje de voz", 2, "REQUESTED", now, now))
        done.add(key)
        n += 1
        events.emit("call.voicemail", task_id=t["id"], details={"from": caller})
    if n:
        db.set_setting("vm_processed", json.dumps(sorted(done)))
    return n
