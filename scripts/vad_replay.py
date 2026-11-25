"""Reproduce el VAD sobre una captura real (data/diag_audio_tmp/<CALL>/): umbral antiguo vs umbral con referencia de eco. Solo lectura."""
import sys, os, json, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.environ["ICO_NO_WORKERS"] = "1"
from app import audiosocket as A

d = sys.argv[1]
v = json.load(open(f"{d}/vad.json"))
t0 = v["t_start"]
with wave.open(f"{d}/out_timeline.wav") as w:
    out = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype("float32")
F = 160
orms = [(i * F / 8000.0, float(np.sqrt((out[i * F:(i + 1) * F] ** 2).mean()))) for i in range(len(out) // F)]
orms = [(t, r) for t, r in orms if r > 0]
frames = [x for x in v["vad"] if len(x) == 6]


def replay(new: bool):
    noise, voiced, silent, in_speech, speaking_until = 80.0, 0, 0, False, 0.0
    segs, start = [], None
    for x in frames:
        t, level = x[0] - t0, x[1]
        sp = any(0 <= t - ot <= 0.02 + 0.0 or False for ot, _ in orms[-1:])  # placeholder (se recalcula abajo)
        recent = [(ot, r) for ot, r in orms if t - 1.0 <= ot <= t]
        sp = any(t - ot <= 0.1 for ot, _ in recent)
        if new:
            w = max(1.0, t) if t < 3.0 else 1.0
            ref = max((r for ot, r in orms if 0 <= t - ot <= w), default=0.0)
            thr = A.speech_threshold(noise, sp, ref)
        else:
            thr = max(350.0, noise * 3.5) if sp else max(150.0, noise * 2.5)
            ref = 0
        if level > thr:
            voiced += 1; silent = 0
        else:
            silent += 1; voiced = max(0, voiced - 1)
            if not in_speech and (not new or ref < 500):
                noise = 0.95 * noise + 0.05 * level
        if not in_speech and voiced >= (8 if sp else 3):
            in_speech, start = True, t
        if in_speech and silent >= 45:
            segs.append((round(start, 2), round(t, 2))); in_speech = False; voiced = silent = 0
    if in_speech:
        segs.append((round(start, 2), round(frames[-1][0] - t0, 2)))
    return segs


print("segmentos de 'voz del llamante' detectados (inicio, fin) en s:")
print("  umbral ANTIGUO :", replay(False))
print("  umbral NUEVO   :", replay(True))
print("turnos reales enviados al STT en la llamada:", [(round(t['t'] - t0, 2), t['stt_text']) for t in v['turns'] if 'stt_text' in t])
