"""Mide en Ollama, con el prompt REAL de Maya, prefill vs generación por turno. Solo lectura (no escribe en la BD)."""
import sys, os, json, time, statistics, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["ICO_NO_WORKERS"] = "1"
from app import agents, phone, convo

a = agents.select_agent("RECEPTION", "hola")
st = convo.new_state()
c = {"mode": "SIP", "extension": "100", "context": "", "transfers": [], "task_id": None,
     "metrics": {"convo": st}, "transcript": []}
import json as _j
TURNS = _j.loads(os.environ["TURNS"]) if os.environ.get("TURNS") else ["Hola, busco trabajo de camarero en Fuerteventura", "Tengo tres años de experiencia", "Sí, puedo empezar el lunes",
         "¿Tengo que registrarme?", "Vale, gracias, hasta luego"]
MODEL = os.environ.get("M", "qwen2.5:7b")
NP = int(os.environ.get("NP", "260"))
NCTX = int(os.environ.get("NCTX", "8192"))


def call(system, user):
    body = {"model": MODEL, "stream": False, "format": "json", "keep_alive": "12h",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "options": {"temperature": 0.3, "num_ctx": NCTX, "num_predict": NP}}
    r = urllib.request.Request("http://127.0.0.1:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time(); d = json.load(urllib.request.urlopen(r, timeout=120)); return (time.time() - t) * 1000, d


walls = []
last = ""
for i, t in enumerate(TURNS):
    c["transcript"].append({"who": "caller", "text": t})
    convo.update(st, t, last)
    static, dyn = phone._turn_prompt(c, a, t)
    system = phone.call_system_prompt(a, lean=True) + "\n\n" + static
    w, d = call(system, dyn)
    walls.append(w)
    try:
        last = json.loads(d["message"]["content"]).get("reply", "")
    except Exception:
        last = d["message"]["content"][:80]
    raw = last
    last = convo.guard(last, st, t, st.get("lang"))
    c["transcript"].append({"who": "agent", "text": last})
    print("   ROL:", st.get("role"), "| RAW:", raw[:90])
    print(f"T{i+1} wall={w:.0f}ms prefill={d.get('prompt_eval_duration',0)/1e6:.0f}ms/{d.get('prompt_eval_count')}tok "
          f"gen={d.get('eval_duration',0)/1e6:.0f}ms/{d.get('eval_count')}tok sys={len(system)}c dyn={len(dyn)}c | {last}")
print("mediana", round(statistics.median(walls)), "max", round(max(walls)))
