"""Analiza la captura temporal de una llamada (data/diag_audio_tmp/<CALL>/): eco, retardo, VAD, turnos. Solo lectura."""
import sys, json, wave, os
import numpy as np

d = sys.argv[1]


def rd(p):
    with wave.open(p) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32")


inn, out = rd(f"{d}/in_timeline.wav"), rd(f"{d}/out_timeline.wav")
v = json.load(open(f"{d}/vad.json"))
t0 = v["t_start"]
print("fin:", v["end_reason"], "| duración s:", round(len(inn) / 8000, 1))
W = 800  # 100 ms
n = min(len(inn), len(out)) // W
print("\n  t(s)  OUT_rms  IN_rms")
rows = []
for i in range(n):
    o, m = out[i * W:(i + 1) * W], inn[i * W:(i + 1) * W]
    ro, rm = float(np.sqrt((o ** 2).mean())), float(np.sqrt((m ** 2).mean()))
    rows.append((i / 10, ro, rm))
for t, ro, rm in rows[::5]:
    print(f" {t:5.1f} {ro:8.0f} {rm:7.0f}")
# 1) ¿el micro contiene lo que sale? correlación cruzada por tramos con salida activa
act = [i for i, (_, ro, _) in enumerate(rows) if ro > 300]
print("\nsalida activa en", len(act), "de", n, "ventanas de 100 ms")
if act:
    a0, a1 = act[0] * W, (act[-1] + 1) * W
    o = out[a0:a1]
    best = None
    for lag in range(0, 4001, 8):  # 0-500 ms
        m = inn[a0 + lag:a1 + lag][: len(o)]
        if len(m) < len(o):
            break
        den = np.linalg.norm(o) * np.linalg.norm(m)
        c = float(np.dot(o, m) / den) if den else 0
        if best is None or abs(c) > abs(best[1]):
            best = (lag, c)
    print(f"correlación máx salida→entrada: {best[1]:.3f} con retardo {best[0] / 8:.0f} ms (≈0 = sin eco; >0,3 = eco claro)")
    # ganancia de acople
    m = inn[a0 + best[0]:a1 + best[0]][: len(o)]
    print("RMS salida", int(np.sqrt((o ** 2).mean())), "| RMS entrada en esa ventana", int(np.sqrt((m ** 2).mean())),
          "| ganancia de acople ≈", round(float(np.sqrt((m ** 2).mean()) / max(1, np.sqrt((o ** 2).mean()))), 3))
# 2) VAD durante la reproducción
vad = [x for x in v["vad"] if len(x) == 6]
sp = [x for x in vad if x[3] == 1]
print("\nframes de entrada:", len(vad), "| con Maya hablando:", len(sp))
if sp:
    lv = np.array([x[1] for x in sp]); th = np.array([x[2] for x in sp])
    print(f"nivel de entrada mientras Maya habla: mediana {np.median(lv):.0f}, máx {lv.max():.0f}, umbral típico {np.median(th):.0f}; "
          f"frames sobre umbral: {(lv > th).sum()} ({100 * (lv > th).mean():.0f} %)")
sil = [x for x in vad if x[3] == 0]
if sil:
    lv = np.array([x[1] for x in sil])
    print(f"nivel de entrada con Maya callada (ruido/voz): mediana {np.median(lv):.0f}, p90 {np.percentile(lv, 90):.0f}, máx {lv.max():.0f}")
print("barge-ins:", [round(x[0] - t0, 2) for x in v["vad"] if len(x) == 2])
print("\nTURNOS / tiempos:")
for t in v["turns"]:
    t = dict(t)
    for k in ("t", "say_start", "say_end", "first_audio_at"):
        if t.get(k):
            t[k] = round(t[k] - t0, 2)
    print(" ", t)
for e in v.get("llm_trace", []):
    print("  LLM:", e.get("kind"), e.get("model"), "wall_ms", e.get("wall_ms"), "first", e.get("first_ms") or e.get("t_first"))
