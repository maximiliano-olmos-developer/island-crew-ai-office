"""Diagnóstico de voz (Fase "Voice Intelligence"): separa FALLO DE TRANSCRIPCIÓN (STT) de FALLO DE COMPRENSIÓN (cerebro).
Parte 1: cada frase se sintetiza con 2 voces de macOS (Paulina, Mónica) a 2 velocidades → 8 kHz → faster-whisper REAL → WER + ¿aparece el dato clave?
Parte 2: la frase de referencia Y la transcrita se pasan al cerebro REAL (Ollama) tras una pregunta del agente.
VOZ SINTÉTICA: no sustituye una prueba con personas reales. Uso: .venv/bin/python -u scripts/voice_diag.py [stt|brain|all]"""
import json, os, re, subprocess, sys, tempfile, time, unicodedata, wave, asyncio
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_diag_"); os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_NO_AUDIOSOCKET"] = "1"
ROOT = os.path.join(os.path.dirname(__file__), ".."); sys.path.insert(0, os.path.join(ROOT, "backend"))
import numpy as np
from fastapi.testclient import TestClient
from app import main, phone, db, llm, voice, convo

IDENT = ["Soy Maximiliano.", "Me llamo Maximiliano.", "Maximiliano Olmos, encantado.", "Sí, soy yo, Maximiliano.", "Maximiliano Olmos Sánchez.",
         "Mi nombre es Maximiliano Olmos.", "Puedes llamarme Maximiliano.", "Maximiliano, sí."]
SHORT = [("¿Cuántos camareros necesitas?", "Tres."), ("¿Dónde es?", "En Fuerteventura."), ("¿Para cuándo?", "Por la mañana."),
         ("¿Cuál prefieres, la opción uno o la dos?", "El segundo."), ("¿Quieres seguir con esa opción?", "Sí."), ("¿Necesitas algo más?", "No."),
         ("¿Cuándo te viene bien?", "El martes, creo."), ("¿Tienes experiencia?", "No estoy seguro.")]
CORR = ["Somos cuatro.", "No, perdona, somos tres.", "Dos camareros y un cocinero.", "Mejor tres camareros y dos cocineros.", "No, cambia el último por un recepcionista."]
QS = ["¿Qué empresa es?", "¿Quién me está llamando?", "¿Y dónde está el puesto?", "¿Cuánto se cobra?", "¿Es presencial?", "¿Qué horario tienen?",
      "¿Qué tendría que hacer?", "¿Por qué han pensado en mí?", "¿Y si no tengo experiencia en eso?", "¿Me puedes explicar un poco más?"]
INTENT = ["Me han llamado porque quieren ofrecerme un puesto de trabajo.", "Llamo de parte de una empresa que quiere hablar con Maximiliano para ofrecerle trabajo.",
          "Oye, que tenemos una vacante y nos gustaría que se pasara por aquí."]
VOICES = [("Paulina", 175), ("Mónica", 235)]
OUT = {}


def norm(s): return " ".join(re.sub(r"[^a-z0-9ñ ]", " ", "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c) or c == "̃")).split())
def wer(ref, hyp):
    r, h = norm(ref).split(), norm(hyp).split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1): d[i][0] = i
    for j in range(len(h) + 1): d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1]))
    return round(d[-1][-1] / max(1, len(r)), 2)


def clip(text, v, rate):
    f = tempfile.mktemp(suffix=".wav")
    subprocess.run(["say", "-v", v, "-r", str(rate), "-o", f, "--file-format=WAVE", "--data-format=LEI16@8000", text], check=True)
    w = wave.open(f); pcm = w.readframes(w.getnframes()); w.close(); os.remove(f)
    return pcm


def part_stt():
    voice.transcribe_pcm(clip("prueba de arranque", "Paulina", 175), None)  # carga del modelo fuera de la medición
    rows = []
    for group, items in (("identidad", IDENT), ("respuesta_corta", [b for _, b in SHORT]), ("correccion", CORR), ("pregunta", QS), ("intencion", INTENT)):
        for t in items:
            for v, rate in VOICES:
                pcm = clip(t, v, rate); t0 = time.time(); r = voice.transcribe_pcm(pcm, None)
                rows.append({"grupo": group, "ref": t, "voz": f"{v}@{rate}", "stt": r["text"], "wer": wer(t, r["text"]), "stt_s": round(time.time() - t0, 2), "dur_s": round(len(pcm) / 16000, 2),
                             "nombre_ok": ("maximiliano" in norm(r["text"])) if "aximiliano" in t else None})
                print(f"  [{group}] WER {rows[-1]['wer']} «{t}» → «{r['text']}»", flush=True)
    OUT["stt"] = rows
    for g in ("identidad", "respuesta_corta", "correccion", "pregunta", "intencion"):
        w = [r["wer"] for r in rows if r["grupo"] == g]; print(f"== {g}: n={len(w)} WER medio={round(sum(w)/len(w), 2)} sin errores={sum(1 for x in w if x == 0)}")
    n = [r["nombre_ok"] for r in rows if r["nombre_ok"] is not None]; print(f"== nombre 'Maximiliano' reconocido: {sum(n)}/{len(n)}")
    print("== STT mediana", sorted(r["stt_s"] for r in rows)[len(rows) // 2], "s")


def start_call():
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION")
    c = phone.start(ext["extension"], "Prueba", "SIP"); return c["id"], agents_of(ext)


def agents_of(ext):
    from app import agents; return agents.get(ext["agent_id"])


async def ask(question, answer):
    cid, a = start_call()
    phone._add(cid, a["id"], question, "100")
    r = await phone.say(cid, answer)
    st = phone._call(cid)["metrics"].get("convo")
    phone.end(cid, "diag"); return r["reply"], st


def part_brain():
    rows = []
    STT = {r["ref"]: r["stt"] for r in OUT.get("stt", []) if r["voz"].startswith("Paulina")}
    for t in IDENT:
        for tag, text in (("ref", t), ("stt", STT.get(t))):
            if text is None: continue
            reply, st = asyncio.run(ask("¿Cómo te llamas?", text))
            ok = "maximiliano" in norm(reply); reask = bool(re.search(r"c[oó]mo te llamas|tu nombre|apellido|me dices tu nombre", reply, re.I))
            rows.append({"grupo": "identidad", "entrada": tag, "texto": text, "respuesta": reply, "usa_nombre": ok, "vuelve_a_preguntar_nombre": reask, "estado_nombre": (st or {}).get("slots")})
            print(f"  [identidad/{tag}] «{text}» → «{reply}» nombre={ok} repregunta={reask}", flush=True)
    for q, a_ in SHORT:
        reply, st = asyncio.run(ask(q, a_)); rows.append({"grupo": "respuesta_corta", "pregunta_agente": q, "texto": a_, "respuesta": reply})
        print(f"  [corta] «{q}» / «{a_}» → «{reply}»", flush=True)
    for t in INTENT:
        reply, st = asyncio.run(ask("¿En qué puedo ayudarte?", t)); rows.append({"grupo": "intencion", "texto": t, "respuesta": reply, "rol": (st or {}).get("role")})
        print(f"  [intención] «{t}» → «{reply}» rol={(st or {}).get('role')}", flush=True)
    OUT["brain"] = rows


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    with TestClient(main.app):
        if which in ("stt", "all"): part_stt()
        if which in ("brain", "all"): part_brain()
    fn = os.path.join(ROOT, "docs", "VOICE-INTELLIGENCE", f"diag_{os.environ.get('ICO_DIAG_TAG', 'antes')}_{which}.json"); os.makedirs(os.path.dirname(fn), exist_ok=True)
    json.dump(OUT, open(fn, "w"), ensure_ascii=False, indent=1); print("Guardado", fn)
