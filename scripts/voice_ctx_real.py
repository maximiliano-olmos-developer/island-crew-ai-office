"""Fase 3.2 gate: audio SINTÉTICO (macOS say, 8 kHz) → faster-whisper real → motor de contexto → Ollama real. Mide cada etapa.
NO es voz humana. Uso: .venv/bin/python -u scripts/voice_ctx_real.py"""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__)); import voice_diag as D
from fastapi.testclient import TestClient
from app import main, phone, voice
CASES = [("¿Cuántos camareros necesitas?", ["Tres."], lambda s: s["workers"].get("camarero") == 3),
         ("¿Qué turno prefieres?", ["Por la mañana.", "Mejor por la tarde."], lambda s: s["slots"].get("schedule") == "tarde"),
         ("¿Tienes experiencia?", ["No estoy seguro."], lambda s: s["slots"].get("experience") == "no seguro"),
         ("¿Dónde está el negocio?", ["Corralejo."], lambda s: s["slots"].get("location") == "Corralejo"),
         ("¿Qué tipo de negocio tienes?", ["Un hotel."], lambda s: s["slots"].get("business") == "hotel"),
         ("¿Cuál es tu cargo?", ["Soy el director."], lambda s: "director" in s["slots"].get("cargo", "") or s.get("role") == "employer")]
rows = []
async def run(q, answers, check, voice_name, rate):
    cid, a = D.start_call(); phone._add(cid, a["id"], q, "100"); last = {}
    for ans in answers:
        pcm = D.clip(ans, voice_name, rate); t0 = time.time(); tr = voice.transcribe_pcm(pcm, None); t_stt = time.time() - t0
        t1 = time.time(); r = await phone.say(cid, tr["text"]); t_brain = time.time() - t1
        st = phone._call(cid)["metrics"].get("convo")
        last = {"pregunta": q, "dicho": ans, "stt": tr["text"], "stt_s": round(t_stt, 2), "cerebro_s": round(t_brain, 2), "respuesta": r["reply"],
                "estado": {k: st.get(k) for k in ("slots", "workers", "role")}, "ok": bool(check(st))}
        print(json.dumps(last, ensure_ascii=False), flush=True); rows.append(last)
        phone._add(cid, a["id"], r["reply"], "100")
    phone.end(cid, "ctx")
with TestClient(main.app):
    voice.transcribe_pcm(D.clip("arranque", "Paulina", 175), None)
    for v, rate in D.VOICES:
        for q, ans, chk in CASES: asyncio.run(run(q, ans, chk, v, rate))
ok = sum(r["ok"] for r in rows); print(f"== {ok}/{len(rows)} turnos con estado correcto")
json.dump(rows, open("docs/VOICE-INTELLIGENCE/ctx_real_audio_sintetico.json", "w"), ensure_ascii=False, indent=1)
