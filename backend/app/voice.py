"""Motor de voz local y gratuito.

- STT: faster-whisper (opcional, se instala con scripts/install_voice.sh).
- TTS: voces nativas de macOS mediante `say` (incluidas en el sistema, coste cero).
- Micrófono: sounddevice (opcional), grabación en el propio Mac con detección de silencio.
Si un componente no está instalado se informa con su estado real; nunca se simula.
"""
import os
import platform
import shutil
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import config

_whisper = None
_whisper_lock = threading.Lock()
_stt_lock = threading.Lock()
_rec: Dict[str, Any] = {"active": False}
WHISPER_SIZE = os.environ.get("ICO_WHISPER_MODEL", "base")


def stt_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


def mic_available() -> bool:
    try:
        import sounddevice  # noqa: F401
        return True
    except Exception:
        return False


def tts_available() -> bool:
    return platform.system() == "Darwin" and shutil.which("say") is not None


def status() -> Dict[str, Any]:
    return {"stt": stt_available(), "stt_model": WHISPER_SIZE, "tts": tts_available(), "mic": mic_available(),
            "sip": shutil.which("asterisk") is not None,
            "platform": platform.system()}


def voices() -> List[Dict[str, str]]:
    if not tts_available():
        return []
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=10).stdout
    res = []
    for line in out.splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) >= 2:
            lang = parts[-1]
            name = " ".join(parts[:-1])
            if lang[:2] in ("es", "en", "de", "it"):
                res.append({"name": name, "lang": lang})
    return res


def _whisper_model():
    global _whisper
    with _whisper_lock:
        if _whisper is None:
            from faster_whisper import WhisperModel
            _whisper = WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8")
        return _whisper


def transcribe(path: Path, language: Optional[str] = None) -> Dict[str, Any]:
    if not stt_available():
        raise RuntimeError("Reconocimiento de voz no instalado. Ejecuta scripts/install_voice.sh")
    t0 = time.time()
    model = _whisper_model()
    with _stt_lock:
        segs, info = model.transcribe(str(path), language=language, vad_filter=True, beam_size=1)
        text = " ".join(s.text.strip() for s in segs).strip()
    return {"text": text, "language": info.language, "latency_s": round(time.time() - t0, 2)}


def speak(text: str, voice: Optional[str] = None, out_path: Optional[Path] = None) -> Dict[str, Any]:
    """Habla por los altavoces del Mac (y guarda el audio si se pide)."""
    if not tts_available():
        raise RuntimeError("Síntesis de voz disponible solo en macOS (comando say)")
    t0 = time.time()
    import unicodedata
    norm = lambda x: "".join(c for c in unicodedata.normalize("NFKD", x.lower()) if not unicodedata.combining(c))
    args = ["say"]
    if voice:
        match = next((v["name"] for v in voices() if norm(v["name"]) == norm(voice) or norm(v["name"]).startswith(norm(voice))), None)
        if match:
            args += ["-v", match]
    if out_path:
        subprocess.run(args + ["-o", str(out_path), "--data-format=LEI16@22050", text], timeout=120, check=False)
    subprocess.Popen(args + [text])
    return {"latency_s": round(time.time() - t0, 2)}


def stop_speaking() -> None:
    """Barge-in: corta la voz en curso cuando el interlocutor habla."""
    if platform.system() == "Darwin":
        subprocess.run(["killall", "say"], capture_output=True)


def record(seconds_max: float = 15.0, silence_s: float = 1.2, out_dir: Path = config.CALLS_DIR) -> Path:
    """Graba del micrófono hasta detectar silencio (o el máximo). Bloqueante: llamar en un hilo."""
    if not mic_available():
        raise RuntimeError("Micrófono no disponible: instala la voz con scripts/install_voice.sh")
    import numpy as np
    import sounddevice as sd
    stop_speaking()
    rate, block = 16000, 1600
    frames: List[Any] = []
    started, quiet = False, 0.0
    t0 = time.time()
    _rec.update(active=True)
    with sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block) as st:
        while time.time() - t0 < seconds_max and _rec["active"]:
            data, _ = st.read(block)
            frames.append(data.copy())
            level = float(np.abs(data).mean())
            if level > 400:
                started, quiet = True, 0.0
            elif started:
                quiet += block / rate
                if quiet >= silence_s:
                    break
            elif time.time() - t0 > 8:
                break  # nadie habla: timeout
    _rec.update(active=False)
    path = out_dir / f"rec_{int(time.time() * 1000)}.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(f.tobytes() for f in frames))
    if not started:
        raise TimeoutError("No se ha detectado voz")
    return path


def cancel_recording() -> None:
    _rec["active"] = False


# ---------------- Utilidades para la centralita (audio telefónico 8 kHz) ----------------
LANG_VOICE_FALLBACK = {"es": ["Mónica", "Monica", "Jorge", "Paulina"], "en": ["Samantha", "Daniel", "Alex"],
                       "de": ["Anna", "Markus"], "it": ["Alice", "Luca"], "fr": ["Thomas", "Amélie"]}


def pick_voice(lang: str = "es", preferred: Optional[str] = None) -> Optional[str]:
    import unicodedata
    norm = lambda x: "".join(c for c in unicodedata.normalize("NFKD", (x or "").lower()) if not unicodedata.combining(c))
    vs = voices()
    if preferred:
        for v in vs:
            if norm(v["name"]) == norm(preferred) and v["lang"][:2] == (lang or "es")[:2]:
                return v["name"]
    for name in LANG_VOICE_FALLBACK.get((lang or "es")[:2], []):
        for v in vs:
            if norm(v["name"]).startswith(norm(name)):
                return v["name"]
    for v in vs:
        if v["lang"][:2] == (lang or "es")[:2]:
            return v["name"]
    return None


def synth_wav(text: str, path: Path, rate: int = 8000, lang: str = "es", voice: Optional[str] = None) -> Path:
    if not tts_available():
        raise RuntimeError("Síntesis de voz disponible solo en macOS (comando say)")
    args = ["say"]
    v = pick_voice(lang, voice)
    if v:
        args += ["-v", v]
    subprocess.run(args + ["-o", str(path), "--file-format=WAVE", f"--data-format=LEI16@{rate}", text],
                   timeout=60, check=True, capture_output=True)
    return path


def synth_pcm(text: str, lang: str = "es", voice: Optional[str] = None, rate: int = 8000) -> bytes:
    """Devuelve PCM lineal 16 bits mono a 8 kHz (formato AudioSocket)."""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = synth_wav(text, Path(td) / "tts.wav", rate=rate, lang=lang, voice=voice)
        with wave.open(str(p), "rb") as w:
            return w.readframes(w.getnframes())


def transcribe_pcm(pcm8k: bytes, language: Optional[str] = None) -> Dict[str, Any]:
    """Reconoce voz de audio telefónico (PCM 16 bits, 8 kHz)."""
    if not stt_available():
        raise RuntimeError("Reconocimiento de voz no instalado. Ejecuta scripts/install_voice.sh")
    import numpy as np
    a = np.frombuffer(pcm8k, dtype="<i2").astype("float32") / 32768.0
    if a.size == 0:
        return {"text": "", "language": language, "latency_s": 0}
    x = np.arange(a.size * 2) / 2.0
    a16 = np.interp(x, np.arange(a.size), a).astype("float32")
    t0 = time.time()
    model = _whisper_model()
    with _stt_lock:  # un único modelo compartido: las llamadas simultáneas se turnan
        segs, info = model.transcribe(a16, language=language, vad_filter=False, beam_size=1,
                                      initial_prompt="Llamada telefónica a Island Crew.")
        text = " ".join(s.text.strip() for s in segs).strip()
    return {"text": text, "language": info.language, "latency_s": round(time.time() - t0, 2)}
