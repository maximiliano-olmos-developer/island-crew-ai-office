"""Proceso auxiliar de reconocimiento de voz sobre la GPU del Mac (MLX). Se ejecuta con el python del entorno del T5 EVO.
Protocolo: una línea JSON por petición {"path": "<audio float32 16 kHz crudo>", "lang": "es"} → una línea JSON con los segmentos."""
import json, os, sys
import numpy as np
import mlx_whisper

REPO = os.environ.get("ICO_MLX_MODEL", "mlx-community/whisper-small-mlx")
LANG = os.environ.get("ICO_STT_LANG", "es")
mlx_whisper.transcribe(np.zeros(16000, dtype="float32"), path_or_hf_repo=REPO, language=LANG)  # carga y calienta
sys.stdout.write(json.dumps({"ready": True}) + "\n"); sys.stdout.flush()
for line in sys.stdin:
    try:
        req = json.loads(line)
        a = np.fromfile(req["path"], dtype="float32")
        r = mlx_whisper.transcribe(a, path_or_hf_repo=REPO, language=req.get("lang") or LANG, condition_on_previous_text=False,
                                   no_speech_threshold=0.6, logprob_threshold=-1.0, fp16=True)
        segs = [{"text": s.get("text", ""), "avg_logprob": s.get("avg_logprob", 0.0), "no_speech_prob": s.get("no_speech_prob", 0.0)}
                for s in r.get("segments", [])]
        out = {"segments": segs, "language": r.get("language")}
    except Exception as e:  # noqa: BLE001
        out = {"error": str(e)}
    sys.stdout.write(json.dumps(out) + "\n"); sys.stdout.flush()
