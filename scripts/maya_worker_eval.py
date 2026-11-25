"""Maya (captación de trabajadores) con el modelo REAL: texto → cerebro. Mide preguntas, URL, afirmaciones no soportadas. No es voz humana."""
import asyncio, json, os, re, sys, tempfile, time
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_maya_"); os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_NO_AUDIOSOCKET"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient
from app import main, phone
SC = {"busca_trabajo": ["Hola, busco trabajo de camarero."], "hay_vacantes": ["¿Hay trabajo en Fuerteventura?"], "como_funciona": ["Busco trabajo, ¿cómo funciona Island Crew?"],
      "gratis": ["Busco trabajo de cocinero, ¿esto es gratis?"], "cv": ["Quiero trabajar de camarero pero no tengo currículum."], "registrar": ["Quiero apuntarme para trabajar."],
      "duda": ["Estoy buscando trabajo, no sé si esto sirve.", "Vale, ¿y cómo me registro?"], "sin_tiempo": ["Busco trabajo de ayudante de cocina.", "Ahora no tengo tiempo."],
      "ya_trabajo": ["Busco trabajo de camarero.", "Es que ya tengo trabajo."], "alojamiento": ["Busco trabajo de camarero, ¿tenéis alojamiento?"],
      "ingles": ["Hi, I'm looking for a job as a waiter."], "aleman": ["Hallo, ich suche Arbeit als Kellner."], "sin_internet": ["Busco trabajo de camarero.", "Ahora no tengo internet."]}
rows = []
async def run(name, turns):
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION"); from app import agents
    a = agents.get(ext["agent_id"]); cid = phone.start(ext["extension"], "Prueba", "SIP")["id"]; out = []
    for t in turns:
        t0 = time.time(); r = await phone.say(cid, t); dt = time.time() - t0
        rep = r["reply"]; st = phone._call(cid)["metrics"].get("convo") or {}
        out.append({"cliente": t, "maya": rep, "s": round(dt, 1), "preguntas": rep.count("?"), "url": "islandcrew.es" in rep, "role": st.get("role"),
                    "inventa": bool(re.search(r"necesitamos|tenemos (ofertas|vacantes)|hay (ofertas|vacantes) de|sueldo|€|euros", rep, re.I)),
                    "pide_datos_cv": bool(re.search(r"cu[aá]ntos a[ñn]os|qu[eé] experiencia|d[oó]nde vives|disponibilidad|cu[aá]ndo podr[ií]as empezar|edad|tienes experiencia", rep, re.I))})
        print(name, json.dumps(out[-1], ensure_ascii=False), flush=True)
    phone.end(cid, "eval"); rows.append({"escenario": name, "turnos": out})
with TestClient(main.app):
    for k, v in SC.items(): asyncio.run(run(k, v))
T = [t for r in rows for t in r["turnos"]]
print("== turnos", len(T), "| >1 pregunta:", sum(t["preguntas"] > 1 for t in T), "| piden datos CV:", sum(t["pide_datos_cv"] for t in T), "| inventan:", sum(t["inventa"] for t in T),
      "| con URL:", sum(t["url"] for t in T), "| mediana s:", sorted(t["s"] for t in T)[len(T) // 2])
json.dump(rows, open(os.path.join(os.path.dirname(__file__), "..", "docs", "VOICE-INTELLIGENCE", f"maya_worker_{sys.argv[1] if len(sys.argv)>1 else 'despues'}.json"), "w"), ensure_ascii=False, indent=1)
