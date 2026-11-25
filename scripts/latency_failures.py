"""Fase 3.1 — comportamiento ante fallos y concurrencia con el Ollama REAL. BD temporal.
Uso: .venv/bin/python -u scripts/latency_failures.py   -> docs/UNIFIED-PLATFORM/perf_fallos.json"""
import asyncio, json, os, sys, tempfile, time
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_fail_")
os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_NO_AUDIOSOCKET"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from fastapi.testclient import TestClient
from app import main, phone, db, llm, config

OUT = {}
def ms(t): return round((time.monotonic() - t) * 1000)
def ext(): return next(e for e in phone.extensions() if e["department"] == "RECEPTION")["extension"]
MSG = [{"role": "system", "content": "Responde en JSON."}, {"role": "user", "content": 'Di {"reply":"hola"}'}]


async def main_():
    real = config.OLLAMA_URL
    # 1. Ollama apagado / puerto cerrado: ¿cuánto tarda en fallar y qué oye el cliente?
    config.OLLAMA_URL = "http://127.0.0.1:9"
    t = time.monotonic()
    try: await llm.chat_stream_json(MSG, None, num_predict=8, timeout=10); r = "sin error"
    except Exception as e: r = type(e).__name__
    OUT["1_ollama_apagado_stream"] = {"resultado": r, "ms": ms(t)}
    c = phone.start(ext(), "Prueba", "SIP"); t = time.monotonic()
    out = await phone.say(c["id"], "Hola, tengo un hotel")
    OUT["1_ollama_apagado_turno_completo"] = {"ms": ms(t), "respuesta": out["reply"][:110], "devolucion_de_llamada_creada": bool(phone._call(c["id"])["task_id"])}
    phone.end(c["id"], "sonda")
    config.OLLAMA_URL = real
    # 2. Modelo inexistente (404)
    t = time.monotonic()
    try: await llm.chat_stream_json(MSG, None, model="modelo-que-no-existe:1b", num_predict=8, timeout=20); r = "sin error"
    except Exception as e: r = f"{type(e).__name__}: {str(e)[:90]}"
    OUT["2_modelo_inexistente"] = {"resultado": r, "ms": ms(t)}
    # 3. Se cuelga durante la inferencia: no debe romper ni dejar la llamada abierta
    c = phone.start(ext(), "Prueba", "SIP"); cid = c["id"]
    await asyncio.sleep(0.5)
    task = asyncio.create_task(phone.say(cid, "Hola, tengo un hotel en Corralejo y necesito cuatro camareros"))
    await asyncio.sleep(1.0); phone.end(cid, "cuelga durante la inferencia")
    try: await asyncio.wait_for(task, 90); r = "turno terminó sin excepción"
    except Exception as e: r = f"{type(e).__name__}: {str(e)[:100]}"
    OUT["3_cuelga_durante_inferencia"] = {"resultado": r, "estado_final": phone._call(cid)["status"]}
    # 4. Dos llamadas a la vez (el modelo atiende en serie): latencia de cada turno
    a, b = phone.start(ext(), "A", "SIP")["id"], phone.start(ext(), "B", "SIP")["id"]
    await asyncio.sleep(10)
    res = {"A": [], "B": []}
    async def run(cid, k):
        for u in ("Hola, tengo un hotel en Corralejo.", "Necesito cuatro camareros.", "¿Cuánto cuesta?"):
            t = time.monotonic(); await phone.say(cid, u); res[k].append(ms(t))
    await asyncio.gather(run(a, "A"), run(b, "B"))
    OUT["4_dos_llamadas_simultaneas_ms_por_turno"] = res
    for x in (a, b): phone.end(x, "sonda")
    # 5. Modelos en memoria al final (¿duplicados?)
    import httpx
    ps = httpx.get(f"{real}/api/ps", timeout=5).json().get("models", [])
    OUT["5_modelos_cargados"] = [{"name": m["name"], "size_vram_mb": round(m["size_vram"] / 1e6), "context": m.get("context_length"), "expires": m.get("expires_at")} for m in ps]
    fn = os.path.join(os.path.dirname(__file__), "..", "docs", "UNIFIED-PLATFORM", "perf_fallos.json")
    json.dump(OUT, open(fn, "w"), ensure_ascii=False, indent=1); print(json.dumps(OUT, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    with TestClient(main.app):
        asyncio.run(main_())
