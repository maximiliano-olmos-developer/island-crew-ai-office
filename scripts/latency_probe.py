"""Sonda de latencia con el Ollama REAL instalado (Fase 3.1). BD temporal: no toca tus datos ni crea clientes/leads.
Separa: carga del modelo · lectura del prompt (prefill) · generación · aplicación.
Uso: .venv/bin/python -u scripts/latency_probe.py [raw|ctx|app|all] [N]   -> docs/UNIFIED-PLATFORM/perf_<etiqueta>.json
Etiqueta: variable ICO_PROBE_TAG (antes|despues)."""
import asyncio, json, os, statistics as st, sys, tempfile, time, platform, subprocess
os.environ["ICO_DATA_DIR"] = tempfile.mkdtemp(prefix="ico_probe_")
os.environ["ICO_NO_WORKERS"] = "1"; os.environ["ICO_NO_AUDIOSOCKET"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
import httpx
from fastapi.testclient import TestClient
from app import main, phone, db, llm, agents, config

URL = config.OLLAMA_URL
CTX_CHAT = 8192 if os.environ.get("ICO_PROBE_TAG", "antes") == "antes" else None  # se rellena abajo
CTX_CALL = 4096 if os.environ.get("ICO_PROBE_TAG", "antes") == "antes" else None
TAG = os.environ.get("ICO_PROBE_TAG", "antes")


def ms(x): return round(x * 1000)
def summ(v):
    v = [x for x in v if x is not None]
    if not v: return None
    return {"n": len(v), "min": min(v), "median": round(st.median(v)), "max": max(v), "all": v}


async def ps():
    async with httpx.AsyncClient(timeout=5) as c:
        return (await c.get(f"{URL}/api/ps")).json().get("models", [])


async def unload(model):
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{URL}/api/generate", json={"model": model, "prompt": "", "keep_alive": 0})
    for _ in range(60):
        if not await ps(): return
        await asyncio.sleep(0.5)


async def req(model, system, user, num_ctx=None, num_predict=110, keep="60m", fmt="json"):
    num_ctx = num_ctx or (4096 if TAG == "antes" else llm.num_ctx())
    body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}], "stream": True,
            "keep_alive": keep if TAG == "antes" else llm.keep_alive(), "options": {"temperature": 0.3, "num_ctx": num_ctx, "num_predict": num_predict}}
    if fmt: body["format"] = fmt
    t0 = time.monotonic(); tf = None; text = ""; last = {}
    async with httpx.AsyncClient(timeout=180) as c:
        async with c.stream("POST", f"{URL}/api/chat", json=body) as r:
            if r.status_code >= 400: raise RuntimeError(f"Ollama {r.status_code}: {(await r.aread())[:200]}")
            async for line in r.aiter_lines():
                if not line.strip(): continue
                ev = json.loads(line); p = (ev.get("message") or {}).get("content", "")
                if p and tf is None: tf = time.monotonic()
                text += p
                if ev.get("done"): last = ev; break
    n = lambda k: round((last.get(k) or 0) / 1e6)
    return {"wall_ms": ms(time.monotonic() - t0), "first_token_ms": ms(tf - t0) if tf else None, "load_ms": n("load_duration"),
            "prompt_tokens": last.get("prompt_eval_count"), "prompt_ms": n("prompt_eval_duration"),
            "gen_tokens": last.get("eval_count"), "gen_ms": n("eval_duration"), "ollama_total_ms": n("total_duration"), "text": text[:140]}


def real_prompts(dept, text="Hola, tengo un hotel en Corralejo y necesito camareros."):
    """Prompt REAL de un turno (el que construye phone.say), para medir tamaño y tiempo de construcción."""
    ext = next(e for e in phone.extensions() if e["department"] == dept)
    a = agents.get(ext["agent_id"])
    c = phone.start(ext["extension"], "Prueba", "SIP"); cid = c["id"]  # modo real de una llamada telefónica (prompt corto de voz)
    c = phone._call(cid)
    t0 = time.perf_counter(); static, prompt = phone._turn_prompt(c, a, text); build_ms = (time.perf_counter() - t0) * 1000
    sysm = phone.call_system_prompt(a) + "\n\n" + static
    phone.end(cid, "sonda")
    return a, sysm, prompt, round(build_ms, 1)


def machine():
    try: mem = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip()
    except Exception: mem = "?"
    try: chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    except Exception: chip = "?"
    return {"os": platform.platform(), "chip": chip, "ram_bytes": mem}


async def part_raw(N, out):
    a, sysA, userA, build = real_prompts("RECEPTION")
    b, sysB, userB, _ = real_prompts("SALES") if any(e["department"] == "SALES" for e in phone.extensions()) else (None, None, None, None)
    model = a["model"] or llm.current_model()
    out["modelo"] = model; out["prompt_reception"] = {"system_chars": len(sysA), "user_chars": len(userA), "build_ms": build}
    # tamaño real en tokens: lectura en frío con num_predict=1
    await unload(model)
    r0 = await req(model, sysA, userA, num_predict=1); out["prompt_tokens_reception"] = r0["prompt_tokens"]
    print("prompt reception: chars", len(sysA) + len(userA), "tokens", r0["prompt_tokens"], flush=True)
    # A. frío real: modelo descargado -> carga + lectura completa + generación
    cold = []
    for i in range(N):
        await unload(model); r = await req(model, sysA, userA); cold.append(r); print("FRIO", i, {k: r[k] for k in r if k != "text"}, flush=True)
    out["A_frio_modelo_descargado"] = cold
    # B. caliente, misma cabecera (la que reutiliza la caché), mensajes de usuario distintos
    warm = []
    for i, u in enumerate(["Cuatro camareros.", "Para diciembre.", "¿Cuánto cuesta?", "Vale, gracias.", "Necesito también dos cocineros."][:max(N, 3)]):
        r = await req(model, sysA, userA + "\n" + u); warm.append(r); print("CALIENTE-misma-cabecera", i, {k: r[k] for k in r if k != "text"}, flush=True)
    out["B_caliente_misma_cabecera"] = warm
    # C. modelo cargado, pero cambia de agente (cabecera distinta): lectura completa sin carga
    if sysB:
        sw = []
        for i in range(N):
            s, u = (sysB, userB) if i % 2 == 0 else (sysA, userA)
            r = await req(model, s, u); sw.append(r); print("CAMBIO-DE-AGENTE", i, {k: r[k] for k in r if k != "text"}, flush=True)
        out["C_modelo_cargado_cabecera_distinta"] = sw
    # D. solo lectura del prompt (num_predict=1) con la cabecera ya en caché y sin ella
    pre = []
    for i in range(N):
        r = await req(model, sysA + f" ({i})", userA, num_predict=1); pre.append(r)  # cabecera cambia desde el final: casi todo cacheado
    out["D_prefill_casi_cacheado"] = pre


async def part_ctx(N, out):
    global CTX_CHAT, CTX_CALL
    CTX_CHAT = CTX_CHAT or llm.num_ctx(); CTX_CALL = CTX_CALL or llm.num_ctx()  # despues: el mismo valor que usa la app
    out["E_num_ctx_usados"] = {"chat": CTX_CHAT, "llamada": CTX_CALL}
    a, sysA, userA, _ = real_prompts("RECEPTION"); model = a["model"] or llm.current_model()
    await unload(model); await req(model, sysA, userA, num_ctx=CTX_CALL, num_predict=1)
    seq = []
    for i in range(N):
        r1 = await req(model, "Responde en JSON.", 'Di {"ok":true}', num_ctx=CTX_CHAT, num_predict=8)       # como llm.chat()
        r2 = await req(model, sysA, userA + "\nhola", num_ctx=CTX_CALL)                                       # como la llamada
        seq.append({"tras_chat_8192": {k: r1[k] for k in ("wall_ms", "load_ms")}, "tras_llamada_4096": {k: r2[k] for k in ("wall_ms", "load_ms", "prompt_tokens", "prompt_ms", "first_token_ms")}})
        print("CTX", i, seq[-1], flush=True)
    out["E_cambio_de_num_ctx"] = seq
    m = await ps(); out["E_ps_contexto"] = [{"name": x["name"], "context_length": x.get("context_length")} for x in m]


async def part_app(N, out):
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION"); model = agents.get(ext["agent_id"])["model"] or llm.current_model()
    turns = [("Hola, tengo un hotel en Corralejo.", "frio"), ("28 habitaciones.", "caliente"), ("Necesito cuatro camareros.", "caliente"), ("¿Cuánto cuesta?", "caliente")]
    res = []
    for rep in range(N):
        await unload(model)
        c = phone.start(ext["extension"], "Prueba", "SIP"); cid = c["id"]
        await asyncio.sleep(float(os.environ.get('ICO_PROBE_FIRST_DELAY', '0.2')))  # saludo + el cliente hablando antes de su primer mensaje
        for u, kind in turns:
            n0 = len(llm.TRACE); marks = {}
            async def sf(s1, _m=marks): _m["first"] = time.monotonic()
            t0 = time.monotonic()
            r = await phone.say(cid, u, speak_first=sf)
            tot = ms(time.monotonic() - t0); tr = list(llm.TRACE)[n0:]
            m = phone._call(cid)["metrics"]
            res.append({"rep": rep, "turno": u, "condicion": kind if rep >= 0 else kind, "total_ms": tot, "primera_frase_ms": ms(marks["first"] - t0) if "first" in marks else None,
                        "llamadas_modelo": len(tr), "traza": tr, "llm_ms": m.get("llm_ms"), "prompt_chars": m.get("prompt_chars"), "aplicacion_ms": tot - sum(t["wall_ms"] for t in tr)})
            print("APP", rep, u, {k: res[-1][k] for k in ("total_ms", "primera_frase_ms", "llamadas_modelo", "aplicacion_ms")}, [(t["kind"], t["wall_ms"], t["load_ms"], t["prompt_tokens"], t["prompt_ms"], t["gen_ms"]) for t in tr], flush=True)
        phone.end(cid, "sonda")
    out["F_app_turnos"] = res


async def main_(what, N):
    out = {"etiqueta": TAG, "fecha": time.strftime("%Y-%m-%d %H:%M"), "maquina": machine(), "n": N, "ollama_en_uso_antes": [m["name"] for m in await ps()]}
    if what in ("raw", "all"): await part_raw(N, out)
    if what in ("ctx", "all"): await part_ctx(N, out)
    if what in ("app", "all"): await part_app(N, out)
    fn = os.path.join(os.path.dirname(__file__), "..", "docs", "UNIFIED-PLATFORM", f"perf_{TAG}_{what}{os.environ.get('ICO_PROBE_SUFFIX', '')}.json")
    json.dump(out, open(fn, "w"), ensure_ascii=False, indent=1); print("\nGuardado", fn, flush=True)


if __name__ == "__main__":
    with TestClient(main.app):
        asyncio.run(main_(sys.argv[1] if len(sys.argv) > 1 else "all", int(sys.argv[2]) if len(sys.argv) > 2 else 3))
