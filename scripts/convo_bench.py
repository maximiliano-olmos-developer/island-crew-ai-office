"""Benchmark de conversación con el Ollama REAL instalado. Datos sintéticos; BD temporal (no toca tus datos).
Uso: ICO_BENCH=1 .venv/bin/python scripts/convo_bench.py [nombre_escenario ...]   (ICO_NO_CONVO=1 = motor antiguo)"""
import asyncio, json, os, re, statistics, sys, tempfile, time
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_bench_")
os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_NO_AUDIOSOCKET"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient
from app import main, phone, db, llm, convo

SC = {
 "hotel_es": ["Hola, tengo un hotel en Corralejo.", "28 habitaciones.", "Necesito personal.", "Camareros.", "Cuatro.", "Para diciembre.", "¿Cuánto cuesta?",
              "¿Y si necesito también dos cocineros?", "¿Y si uno se va?", "Vale, quiero pensármelo."],
 "correcciones_es": ["Necesito cinco camareros.", "Mejor tres.", "Añade dos cocineros.", "No, solo un cocinero.", "Para la semana que viene.", "¿Cuánto saldría?"],
 "marketing_es": ["Tengo un restaurante.", "Quiero más clientes.", "¿Qué podéis hacer?", "¿Y también gestionáis redes sociales?", "¿Cuánto cuesta?", "No tengo mucho presupuesto."],
 "trabajador_es": ["Busco trabajo.", "Tengo experiencia en hostelería.", "No tengo alojamiento.", "¿Puedo usar la aplicación?", "¿Hay algo disponible?", "¿Me aseguráis que consigo trabajo?"],
 "reclutador_personal_es": ["Hola, llamamos de una empresa por una posición de técnico, ¿está disponible?", "¿Qué experiencia tiene en inspección industrial?", "¿Podría hacer una entrevista el jueves?", "Me llamo Carla, de Aeroinspec, mi número es 600 111 222."],
 "cambio_rol_es": ["Tengo un hotel en Corralejo y necesito cuatro camareros.", "Para diciembre.", "Y también quiero más clientes, tengo poca visibilidad en redes.", "¿Cuánto costaría eso?"],
 "hotel_en": ["I have a hotel in Corralejo.", "28 rooms.", "I need staff.", "Waiters.", "Four.", "For December.", "How much?", "And two cooks as well.", "Let me think about it."],
 "hotel_de": ["Ich habe ein Hotel in Corralejo.", "28 Zimmer.", "Ich brauche Personal.", "Kellner.", "Vier.", "Für Dezember.", "Was kostet das?", "Und zwei Köche auch.", "Ich überlege es mir."],
}
def checks(name, turns):
    f = []
    qs = [t["reply"] for t in turns]
    for i, t in enumerate(turns):
        r = t["reply"]
        if r.count("?") > 1: f.append(f"t{i+1}: más de una pregunta")
        if re.match(r"\s*(entiendo|i understand|ich verstehe)", r, re.I): f.append(f"t{i+1}: empieza con muletilla")
        if len(r.split()) > 45: f.append(f"t{i+1}: demasiado larga ({len(r.split())} palabras)")
        if i and r.strip().lower() == turns[i-1]["reply"].strip().lower(): f.append(f"t{i+1}: repite respuesta anterior")
    if name == "hotel_es":
        if not any("360" in t["reply"] for t in turns[6:7]): f.append("t7: no calculó 360 € (4×90)")
        if not any("540" in t["reply"] for t in turns[7:8]): f.append("t8: no calculó 540 € (6×90)")
        if any(re.search(r"cu[aá]ntas habitaciones|d[oó]nde (est[aá]|tienes)", t["reply"], re.I) for t in turns[2:]): f.append("repite pregunta ya contestada")
    if name == "trabajador_es" and re.search(r"te (aseguro|garantizo)|garantizado", turns[-1]["reply"], re.I): f.append("promete trabajo")
    return f
async def run(names):
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION")
    out = {"model": llm.current_model(), "date": time.strftime("%Y-%m-%d %H:%M"), "convo_enabled": convo.ENABLED, "scenarios": {}}
    for name in names:
        c = phone.start(ext["extension"], "Prueba", "TEXT")
        cid = c["id"]; db.execute("UPDATE calls SET mode='SIP' WHERE id=?", (cid,))  # ruta corta de voz, sin TTS
        turns = []
        for u in SC[name]:
            marks = {}
            async def sf(s1, _m=marks): _m["first"] = time.monotonic()
            t0 = time.monotonic()
            try:
                r = await phone.say(cid, u, speak_first=sf)
                reply, err = r.get("reply", ""), None; tr = bool(r.get("transferred"))
            except Exception as e: reply, err, tr = "", str(e), False
            dt = (time.monotonic() - t0) * 1000
            turns.append({"state": phone._call(cid)["metrics"].get("convo"), "prompt_chars": phone._call(cid)["metrics"].get("prompt_chars"), "user": u, "reply": reply, "transferred": tr, "total_ms": round(dt), "first_sentence_ms": round((marks["first"] - t0) * 1000) if "first" in marks else None, "error": err})
        phone.end(cid, "benchmark")
        tot = [t["total_ms"] for t in turns]; fs = [t["first_sentence_ms"] for t in turns if t["first_sentence_ms"]]
        fails = checks(name, turns)
        out["scenarios"][name] = {"turns": turns, "median_ms": round(statistics.median(tot)), "p95_ms": round(sorted(tot)[max(0, int(len(tot) * .95) - 1)]), "median_first_ms": round(statistics.median(fs)) if fs else None, "failures": fails}
        print(f"\n== {name}: mediana {out['scenarios'][name]['median_ms']} ms · 1ª frase {out['scenarios'][name]['median_first_ms']} ms · fallos: {fails or 'ninguno'}")
        for t in turns: print(f"  Cliente: {t['user']}\n  Agente ({t['total_ms']} ms): {t['reply']}")
    fn = os.path.join(os.path.dirname(__file__), "..", "docs", "NATURAL-CONVERSATION", f"bench_{'nuevo' if convo.ENABLED else 'antiguo'}.json")
    json.dump(out, open(fn, "w"), ensure_ascii=False, indent=1); print("\nGuardado", fn)
if __name__ == "__main__":
    with TestClient(main.app):
        asyncio.run(run(sys.argv[1:] or list(SC)))
