"""Voces neuronales locales (Kokoro, pesos Apache-2.0) para que los agentes suenen como personas reales.

- Todo en local y gratis: el modelo (~350 MB) vive en el disco T5 o en data/voces/kokoro.
- Cada agente tiene su voz: una voz base o una MEZCLA de voces (p. ej. «ef_dora*0.7+if_sara*0.3»),
  así varios agentes suenan distintos aunque Kokoro solo traiga tres voces en español.
- Si el modelo no está disponible se usa la voz de macOS (nunca se queda la llamada sin voz).

Formato de voz de un agente:  «kokoro:ef_dora*0.7+if_sara*0.3|Mónica»  (lo que va tras «|» es la voz de macOS de respaldo).
"""
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import config

_lock = threading.Lock()
_engine: Dict[str, Any] = {"k": None, "dir": None, "error": None}

# Idiomas de Kokoro según el idioma de la llamada
LANGS = {"es": "es", "en": "en-us", "it": "it", "pt": "pt-br", "fr": "fr-fr"}


def model_dirs() -> List[Path]:
    env = os.environ.get("ICO_VOICES_DIR")
    out = [Path(env)] if env else []
    out += [config.DATA_DIR / "voces" / "kokoro", Path("/Volumes/T5 EVO/IslandCrew/ai-office/voces/kokoro")]
    return out


def model_dir() -> Optional[Path]:
    for d in model_dirs():
        if (d / "kokoro-v1.0.onnx").exists() and (d / "voices-v1.0.bin").exists():
            return d
    return None


def installed() -> bool:
    try:
        import kokoro_onnx  # noqa: F401
    except Exception:
        return False
    return model_dir() is not None


def _get():
    if _engine["k"] is not None:
        return _engine["k"]
    with _lock:
        if _engine["k"] is None:
            d = model_dir()
            if not d:
                raise RuntimeError("Voces neuronales no instaladas (ejecuta scripts/install_voices.sh)")
            from kokoro_onnx import Kokoro
            _engine["k"] = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))
            _engine["dir"] = str(d)
    return _engine["k"]


def voices() -> List[str]:
    try:
        return sorted(_get().get_voices())
    except Exception:  # noqa: BLE001
        return []


def parse(spec: str) -> Tuple[List[Tuple[str, float]], Optional[str]]:
    """«kokoro:ef_dora*0.7+if_sara*0.3|Mónica» → ([("ef_dora",0.7),("if_sara",0.3)], "Mónica")."""
    s = (spec or "").strip()
    fallback = None
    if "|" in s:
        s, fallback = s.split("|", 1)
    s = s.split(":", 1)[1] if s.lower().startswith("kokoro:") else s
    parts = []
    for p in s.split("+"):
        p = p.strip()
        if not p:
            continue
        name, _, w = p.partition("*")
        try:
            weight = float(w) if w else 1.0
        except ValueError:
            weight = 1.0
        parts.append((name.strip(), max(0.0, weight)))
    return parts, (fallback or "").strip() or None


def is_neural(spec: Optional[str]) -> bool:
    return bool(spec) and spec.strip().lower().startswith("kokoro:")


# Pronunciación de nombres propios en inglés con las voces españolas (si no, «Island Crew» suena «Islan Creu»)
LEXICON_ES = {"Island Crew": "Áilan Crú", "island crew": "Áilan Crú", "ISLAND CREW": "Áilan Crú", "Instagram": "Ínstagram",
              "TikTok": "Tic Toc", "YouTube": "Iutúb", "WhatsApp": "Guásap", "email": "imeil", "online": "onláin", "web": "güeb"}


def _lexicon(text: str, lang: str) -> str:
    if (lang or "es")[:2] != "es":
        return text
    import re
    for k, v in LEXICON_ES.items():
        text = re.sub(r"(?<![\wáéíóúñ])" + re.escape(k) + r"(?![\wáéíóúñ])", v, text)
    return text


def synth(text: str, spec: str, lang: str = "es", speed: float = 1.0):
    """Devuelve (audio float32, 24000). Mezcla las voces indicadas con sus pesos."""
    import numpy as np
    k = _get()
    parts, _ = parse(spec)
    known = set(k.get_voices())
    parts = [(n, w) for n, w in parts if n in known and w > 0] or [("ef_dora", 1.0)]
    if len(parts) == 1:
        style = parts[0][0]
    else:
        tot = sum(w for _, w in parts)
        style = sum(k.get_voice_style(n) * (w / tot) for n, w in parts)
    t0 = time.time()
    with _lock:  # el motor no es reentrante: las frases se turnan (cada una tarda <1 s)
        audio, sr = k.create(_lexicon(text, lang), voice=style, speed=max(0.7, min(1.4, speed)), lang=LANGS.get((lang or "es")[:2], "es"))
    _engine["last_ms"] = round((time.time() - t0) * 1000)
    return np.asarray(audio, dtype="float32"), int(sr)


def resample(a, sr_in: int, sr_out: int):
    """Remuestreo con filtro paso bajo (para pasar de 24 kHz a la línea telefónica de 8 kHz sin distorsión)."""
    import numpy as np
    if sr_in == sr_out:
        return a
    if sr_in % sr_out == 0:
        f = sr_in // sr_out
        n = 63
        t = np.arange(n) - (n - 1) / 2
        cutoff = 0.45 / f
        h = 2 * cutoff * np.sinc(2 * cutoff * t) * np.hamming(n)
        h /= h.sum()
        return np.convolve(a, h, mode="same")[::f].astype("float32")
    x = np.arange(0, len(a), sr_in / sr_out)
    return np.interp(x, np.arange(len(a)), a).astype("float32")


def to_pcm16(a) -> bytes:
    import numpy as np
    return (np.clip(a, -1.0, 1.0) * 32767).astype("<i2").tobytes()


def status() -> Dict[str, Any]:
    d = model_dir()
    try:
        import kokoro_onnx  # noqa: F401
        lib = True
    except Exception:
        lib = False
    return {"engine": "Kokoro (local)", "library": lib, "model_dir": str(d) if d else None, "ready": lib and d is not None,
            "searched": [str(x) for x in model_dirs()], "last_ms": _engine.get("last_ms")}
