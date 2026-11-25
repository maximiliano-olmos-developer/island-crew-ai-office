"""Motor de voz local y gratuito.

- STT: faster-whisper (opcional, se instala con scripts/install_voice.sh).
- TTS: voces nativas de macOS mediante `say` (incluidas en el sistema, coste cero).
- Micrófono: sounddevice (opcional), grabación en el propio Mac con detección de silencio.
Si un componente no está instalado se informa con su estado real; nunca se simula.
"""
import os
import re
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
_pa_lock = threading.Lock()  # PortAudio: no se reinicia la lista de micrófonos mientras se graba
WHISPER_SIZE = os.environ.get("ICO_WHISPER_MODEL", "small")  # «base» entendía mal; «small» acierta mucho más y sigue tardando ~1 s
STT_LANG = os.environ.get("ICO_STT_LANG", "es")  # sin fijar idioma, Whisper "oía" ruso o japonés en el ruido
_PHANTOM = ("thank you", "thanks for watching", "gracias por ver", "subtítulos", "subtitulos", "amara.org", "suscríbete", "suscribete")
# Desactivado por defecto: medido con audio real, Whisper devuelve el texto de este sesgo ("Tres, dos, cuatro", nombres de lugares) cuando el audio es casi silencio.
STT_PROMPT = os.environ.get("ICO_STT_PROMPT", "")
_STT_KW = dict(initial_prompt=(STT_PROMPT or None), beam_size=5, condition_on_previous_text=False, no_speech_threshold=0.6, log_prob_threshold=-1.0,
               temperature=(0.0, 0.2), vad_filter=True,
               vad_parameters=dict(onset=0.4, offset=0.3, min_silence_duration_ms=400, speech_pad_ms=200))


def _prep_audio(a):
    """Quita NaN/inf (causaban los avisos de overflow) y sube el volumen sin saturar: el teléfono llega muy bajo."""
    import numpy as np
    a = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
    if a.size > 400:  # sin graves (< 300 Hz): el retumbo del micrófono dominaba la normalización y tapaba la voz
        X = np.fft.rfft(a)
        f = np.fft.rfftfreq(a.size, 1 / 8000.0)
        a = np.fft.irfft(X * np.clip((f - 200.0) / 120.0, 0.0, 1.0), a.size)
    pk = float(np.max(np.abs(a))) if a.size else 0.0
    if pk > 1e-4:
        a = a * min(0.9 / pk, 8.0)
    return a.astype("float32")


def _clean_segments(segs) -> str:
    """Descarta lo que Whisper inventa con ruido: segmentos dudosos, otros alfabetos y frases fantasma."""
    out = []
    for sg in segs:
        t = sg.text.strip()
        lp = getattr(sg, "avg_logprob", 0.0)
        if not t or lp < -1.3 or (getattr(sg, "no_speech_prob", 0.0) > 0.6 and lp < -0.8):
            continue
        out.append(t)
    text = " ".join(out).strip()
    if re.search(r"[\u0400-\u04FF\u3040-\u30FF\u4E00-\u9FFF\u0600-\u06FF]", text):
        return ""
    low = text.lower().strip(" .!¡¿?")
    if len(low) < 40 and any(low.startswith(p) for p in _PHANTOM):
        return ""
    solo = re.sub(r"[^a-záéíóúñü]", "", low)
    if len(solo) >= 6 and len(set(solo)) <= 4:  # «jajajaja», «aaaa»: ruido, no palabras
        return ""
    return text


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


def input_devices(refresh: bool = True) -> List[Dict[str, Any]]:
    """Micrófonos que macOS ofrece a la oficina AHORA (se vuelve a consultar para ver los recién conectados: AirPods, USB…)."""
    if not mic_available():
        return []
    import sounddevice as sd
    if refresh and _pa_lock.acquire(blocking=False):
        try:  # PortAudio guarda la lista del arranque: se reinicia para ver dispositivos nuevos
            sd._terminate()
            sd._initialize()
        except Exception:  # noqa: BLE001
            pass
        finally:
            _pa_lock.release()
    try:
        default_in = sd.default.device[0]
    except Exception:  # noqa: BLE001
        default_in = -1
    out = []
    for i, d in enumerate(sd.query_devices()):
        if d.get("max_input_channels", 0) > 0:
            out.append({"index": i, "name": d["name"], "channels": d["max_input_channels"],
                        "rate": int(d.get("default_samplerate") or 0), "default": i == default_in})
    return out


def pick_input_device() -> Any:
    """Micrófono elegido en Centralita → Ajustes; si no hay ninguno elegido, el predeterminado del sistema;
    y si el sistema no tiene predeterminado (error «device -1»), el primero que exista."""
    from . import db
    devs = input_devices(refresh=not _rec["active"])
    if not devs and not _rec["active"]:
        # El micrófono del iPhone (Continuidad) tarda unos segundos en aparecer al desbloquear el iPhone: se espera un poco
        for _ in range(4):
            time.sleep(1.5)
            devs = input_devices(refresh=True)
            if devs:
                break
    if not devs:
        raise RuntimeError("Ahora mismo no hay ningún micrófono conectado al Mac. Para usar el del iPhone: desbloquéalo, déjalo "
                           "cerca del Mac (Bluetooth y wifi activados) y elige «Micrófono de iPhone» en Ajustes del Sistema → "
                           "Sonido → Entrada. La oficina lo detecta sola en unos segundos.")
    want = (db.get_setting("mic_device") or "").strip()
    if want:
        m = next((d for d in devs if d["name"] == want), None)
        if m:
            return m["index"]
    m = next((d for d in devs if d["default"]), None) or next((d for d in devs if "iphone" in d["name"].lower()), None)
    return (m or devs[0])["index"]


_mic_watch: Dict[str, Any] = {"names": None}


def watch_mics() -> Optional[Dict[str, Any]]:
    """Vigila los micrófonos conectados (iPhone por Continuidad, AirPods, USB…) y avisa cuando aparecen o desaparecen.
    No toca el audio mientras se graba."""
    if _rec["active"] or not mic_available():
        return None
    try:
        names = sorted(d["name"] for d in input_devices(refresh=True))
    except Exception:  # noqa: BLE001
        return None
    prev = _mic_watch["names"]
    _mic_watch["names"] = names
    if prev is None or names == prev:
        return None
    return {"added": [n for n in names if n not in prev], "removed": [n for n in prev if n not in names], "now": names}


def mic_test(seconds: float = 3.0) -> Dict[str, Any]:
    """Prueba REAL del micrófono: graba unos segundos y mide el nivel (habla mientras tanto)."""
    import numpy as np
    import sounddevice as sd
    dev = pick_input_device()
    name = sd.query_devices(dev)["name"]
    rate, block = 16000, 1600
    peak, mean_sum, n = 0.0, 0.0, 0
    with _pa_lock, sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block, device=dev) as st:
        t0 = time.time()
        while time.time() - t0 < seconds:
            data, _ = st.read(block)
            lvl = float(np.abs(data).mean())
            peak, mean_sum, n = max(peak, lvl), mean_sum + lvl, n + 1
    avg = mean_sum / max(n, 1)
    return {"device": name, "peak": round(peak), "avg": round(avg), "voice_detected": peak > 400,
            "silent": peak < 30, "threshold": 400}


IS_WIN = platform.system() == "Windows"

_WIN_PS = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$lang = $env:ICO_LANG
$v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $lang } | Select-Object -First 1
if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }
$s.Rate = [int]$env:ICO_WRATE
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo([int]$env:ICO_RATE, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile($env:ICO_OUT, $fmt)
$s.Speak($env:ICO_TEXT)
$s.Dispose()
"""


def _win_wav(text: str, path: Path, rate: int = 22050, lang: str = "es", wpm: Optional[int] = None) -> Path:
    """Windows: voz del sistema (SAPI) mediante PowerShell. Sin dependencias extra."""
    import tempfile
    ps = Path(tempfile.gettempdir()) / "ico_sapi.ps1"
    ps.write_text(_WIN_PS, encoding="utf-8")
    wrate = 0 if not wpm else max(-10, min(10, round((wpm - 175) / 25)))
    env = dict(os.environ, ICO_TEXT=text, ICO_OUT=str(path), ICO_LANG=(lang or "es")[:2], ICO_RATE=str(rate), ICO_WRATE=str(wrate))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps)],
                   env=env, timeout=60, check=True, capture_output=True)
    return path


def _play_cmd(p) -> list:
    """Orden para reproducir un WAV en este sistema (macOS: afplay; Windows: SoundPlayer)."""
    if IS_WIN:
        return ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                f"(New-Object System.Media.SoundPlayer '{p}').PlaySync()"]
    return ["afplay", str(p)]


def tts_available() -> bool:
    if IS_WIN:
        return shutil.which("powershell") is not None
    return platform.system() == "Darwin" and shutil.which("say") is not None


def status() -> Dict[str, Any]:
    from . import neuralvoice
    return {"stt": stt_available(), "stt_model": WHISPER_SIZE, "tts": tts_available() or neuralvoice.installed(),
            "neural": neuralvoice.status(), "mic": mic_available(),
            "sip": shutil.which("asterisk") is not None,
            "platform": platform.system()}


_VOICES_CACHE: Dict[str, Any] = {"at": 0.0, "list": []}


def voices() -> List[Dict[str, str]]:
    """Voces instaladas (se consulta a macOS como mucho una vez por minuto: así cada frase no espera a `say -v ?`)."""
    if IS_WIN or not tts_available():
        return []
    import time as _t
    if _VOICES_CACHE["list"] and _t.time() - _VOICES_CACHE["at"] < 60:
        return _VOICES_CACHE["list"]
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=10).stdout
    res = []
    for line in out.splitlines():
        parts = line.split("#", 1)[0].split()
        if len(parts) >= 2:
            lang = parts[-1]
            name = " ".join(parts[:-1])
            if lang[:2] in ("es", "en", "de", "it"):
                res.append({"name": name, "lang": lang})
    _VOICES_CACHE.update(at=_t.time(), list=res)
    return res


def _whisper_model():
    global _whisper
    with _whisper_lock:
        if _whisper is None:
            from faster_whisper import WhisperModel
            _whisper = WhisperModel(WHISPER_SIZE, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("ICO_STT_THREADS", "8")))  # medido: 8 hilos ≈ −14 % que 4
        return _whisper


def transcribe(path: Path, language: Optional[str] = None) -> Dict[str, Any]:
    if not stt_available():
        raise RuntimeError("Reconocimiento de voz no instalado. Ejecuta scripts/install_voice.sh")
    t0 = time.time()
    model = _whisper_model()
    with _stt_lock:
        segs, info = model.transcribe(str(path), language=language or STT_LANG, **_STT_KW)
        text = fix_brand(_clean_segments(segs))
    return {"text": text, "language": info.language, "latency_s": round(time.time() - t0, 2)}


_play: Dict[str, Any] = {"proc": None}


def speaking() -> bool:
    p = _play["proc"]
    return bool(_play.get("busy")) or (p is not None and p.poll() is None)


_queue: List[Any] = []
_qcond = threading.Condition()


def _queue_worker() -> None:
    while True:
        with _qcond:
            while not _queue:
                _play["busy"] = False
                _qcond.wait()
            text, spec, lang = _queue.pop(0)
            _play["busy"] = True
        try:
            speak(text, spec, lang=lang, _from_queue=True)
        except Exception:  # noqa: BLE001
            continue
        p = _play.get("proc")
        while p is not None and p.poll() is None:
            time.sleep(0.03)


_qthread: Dict[str, Any] = {"t": None}


def speak_sequence(items: List[Any], lang: str = "es") -> None:
    """Pone frases en la cola de voz (cada una con la voz de su agente). Se dicen en orden, sin cortarse entre sí;
    mientras haya algo en cola speaking() es True (el manos libres no escucha a la propia IA)."""
    if _qthread["t"] is None or not _qthread["t"].is_alive():
        _qthread["t"] = threading.Thread(target=_queue_worker, daemon=True)
        _qthread["t"].start()
    with _qcond:
        for text, spec in items:
            if text and text.strip():
                _queue.append((text, spec, lang))
        if _queue:
            _play["busy"] = True
        _qcond.notify()


def wait_speaking(timeout: float = 120.0) -> None:
    t0 = time.time()
    while speaking() and time.time() - t0 < timeout:
        time.sleep(0.1)


def speak(text: str, voice: Optional[str] = None, out_path: Optional[Path] = None, lang: str = "es",
          _from_queue: bool = False) -> Dict[str, Any]:
    """Habla por los altavoces del Mac (y guarda el audio si se pide). Voz neuronal si el agente la tiene."""
    if _neural(voice):
        try:
            import tempfile
            t0 = time.time()
            p = Path(out_path) if out_path else Path(tempfile.gettempdir()) / f"ico_tts_{int(time.time() * 1000)}.wav"
            synth_wav(text, p, rate=24000, lang=lang, voice=voice)
            if not _from_queue:
                stop_speaking()
            _play["proc"] = subprocess.Popen(_play_cmd(p))
            return {"latency_s": round(time.time() - t0, 2), "engine": "neural"}
        except Exception:  # noqa: BLE001
            pass
    if not tts_available():
        raise RuntimeError("Síntesis de voz disponible solo en macOS (comando say)")
    t0 = time.time()
    if IS_WIN:
        import tempfile
        p = Path(out_path) if out_path else Path(tempfile.gettempdir()) / f"ico_tts_{int(time.time() * 1000)}.wav"
        _win_wav(text, p, 22050, lang, parse_spec(voice)[1])
        if not _from_queue:
            stop_speaking()
        _play["proc"] = subprocess.Popen(_play_cmd(p))
        return {"latency_s": round(time.time() - t0, 2), "engine": "windows"}
    import unicodedata
    norm = lambda x: "".join(c for c in unicodedata.normalize("NFKD", x.lower()) if not unicodedata.combining(c))
    args = ["say"]
    names, rate_wpm = parse_spec(voice)
    for want in names:
        match = next((v["name"] for v in voices() if norm(v["name"]) == norm(want) or norm(v["name"]).startswith(norm(want))), None)
        if match:
            args += ["-v", match]
            break
    if rate_wpm:
        args += ["-r", str(rate_wpm)]
    if out_path:
        subprocess.run(args + ["-o", str(out_path), "--data-format=LEI16@22050", text], timeout=120, check=False)
    if not _from_queue:
        stop_speaking()
    _play["proc"] = subprocess.Popen(args + [text])
    return {"latency_s": round(time.time() - t0, 2), "engine": "macos"}


def stop_speaking() -> None:
    """Barge-in: corta la voz en curso de la oficina y vacía la cola (solo la suya, no el audio de otras apps)."""
    try:
        with _qcond:
            _queue.clear()
    except NameError:
        pass
    p = _play.get("proc")
    if p is not None and p.poll() is None:
        try:
            p.terminate()
        except Exception:  # noqa: BLE001
            pass


def _speech_span(a16):
    """(inicio, fin) en muestras de la voz que hay en el audio, () si no hay, None si Silero no está disponible.
    Usa el detector de voz neuronal (Silero) que ya trae faster-whisper: no se confunde con ruido, eco ni micrófonos bajos."""
    try:
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        ts = get_speech_timestamps(a16, VadOptions(onset=0.45, offset=0.3, min_speech_duration_ms=200,
                                                   min_silence_duration_ms=300, speech_pad_ms=0))
    except Exception:  # noqa: BLE001
        return None
    return (ts[0]["start"], ts[-1]["end"]) if ts else ()


def record(seconds_max: float = 15.0, silence_s: float = 1.0, out_dir: Path = config.CALLS_DIR, wait_s: float = 8.0) -> Path:
    """Graba del micrófono hasta que la persona termina de hablar (o el máximo). Bloqueante: llamar en un hilo.
    El final de frase lo decide un detector de voz neuronal (Silero); si no está, se usa un umbral de volumen adaptativo."""
    if not mic_available():
        raise RuntimeError("Micrófono no disponible: instala la voz con scripts/install_voice.sh")
    import numpy as np
    import sounddevice as sd
    stop_speaking()
    rate, block = 16000, 1600
    frames: List[Any] = []
    started, quiet = False, 0.0
    noise: List[float] = []
    voiced = 0
    use_vad = _speech_span(np.zeros(rate, dtype="float32")) is not None
    dev = pick_input_device()  # espera unos segundos si el micrófono del iPhone aún se está conectando
    t0 = time.time()
    _rec.update(active=True)
    n_blocks = 0
    with _pa_lock, sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block, device=dev) as st:
        while time.time() - t0 < seconds_max and _rec["active"]:
            data, _ = st.read(block)
            frames.append(data.copy())
            n_blocks += 1
            if use_vad:
                if n_blocks % 2:  # el análisis se hace cada 0,2 s
                    continue
                a = _prep_audio(np.concatenate(frames).astype("float32").reshape(-1) / 32768.0)
                span = _speech_span(a)
                if span:
                    if span[1] - span[0] >= 0.25 * rate:
                        started = True
                    quiet = (a.size - span[1]) / rate
                    if started and quiet >= silence_s:
                        break
                elif not started and time.time() - t0 > wait_s:
                    break  # nadie habla: timeout
                continue
            level = float(np.abs(data).mean())
            if len(noise) < 3 and not started:  # primeras décimas: ruido de fondo
                noise.append(level)
                continue
            floor = sorted(noise)[len(noise) // 2] if noise else 50.0
            thr = max(120.0, min(900.0, floor * 3.0))
            if level > thr:
                voiced += 1
                if voiced >= 2:  # dos bloques seguidos (0,2 s) para no saltar con un golpe
                    started, quiet = True, 0.0
            elif started:
                voiced = 0
                quiet += block / rate
                if quiet >= silence_s:
                    break
            else:
                voiced = 0
                noise.append(level)
                noise = noise[-20:]
                if time.time() - t0 > wait_s:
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


def parse_spec(spec: Optional[str]):
    """«Jorge,Juan,Mónica@170» → (["Jorge", "Juan", "Mónica"], 170). Velocidad 0 = la de la voz."""
    spec = (spec or "").strip()
    rate = 0
    if "@" in spec:
        spec, r = spec.rsplit("@", 1)
        rate = int(r) if r.strip().isdigit() else 0
    if spec.lower().startswith("kokoro:"):  # voz neuronal: las voces de macOS van tras «|» como respaldo
        spec = spec.split("|", 1)[1] if "|" in spec else ""
    names = [n.strip() for n in spec.split(",") if n.strip()]
    return names, max(0, min(rate, 320))


def _neural(voice: Optional[str]) -> bool:
    from . import neuralvoice
    return neuralvoice.is_neural(voice) and neuralvoice.installed()


def _neural_audio(text: str, voice: str, lang: str, rate: int):
    """Voz neuronal (Kokoro) a la frecuencia pedida. La velocidad del agente (palabras/min) se pasa a factor."""
    from . import neuralvoice
    wpm = parse_spec(voice)[1]
    lg = (lang or "es")[:2]
    if lg not in neuralvoice.LANGS:
        raise RuntimeError(f"Kokoro no tiene {lg}: se usa la voz del sistema")  # p. ej. alemán → Anna (macOS)
    spec = "af_heart" if lg == "en" else voice.rsplit("@", 1)[0]  # inglés: voz inglesa nativa, no la española con acento
    a, sr = neuralvoice.synth(text, spec, lang=lang, speed=(wpm / 175.0) if wpm else 1.0)
    return neuralvoice.resample(a, sr, rate)


def pick_voice(lang: str = "es", preferred: Optional[str] = None) -> Optional[str]:
    """Primera voz instalada de la lista preferida (en el idioma de la llamada); si no, una del idioma."""
    import unicodedata
    norm = lambda x: "".join(c for c in unicodedata.normalize("NFKD", (x or "").lower()) if not unicodedata.combining(c))
    vs = voices()
    for pref in parse_spec(preferred)[0]:
        for v in vs:
            if norm(v["name"]) == norm(pref) and v["lang"][:2] == (lang or "es")[:2]:
                return v["name"]
    for name in LANG_VOICE_FALLBACK.get((lang or "es")[:2], []):
        for v in vs:
            if norm(v["name"]).startswith(norm(name)):
                return v["name"]
    for v in vs:
        if v["lang"][:2] == (lang or "es")[:2]:
            return v["name"]
    return None


def say_domains(text: str) -> str:
    """Direcciones web y correos se pronuncian como se dicen: «island crew punto es», «hola arroba island crew punto es»."""
    text = re.sub(r"\b([\w.-]+)@islandcrew\.es\b", lambda m: f"{m.group(1)} arroba island crew punto es", text, flags=re.I)
    text = re.sub(r"\b(?:www\.)?islandcrew\.es\b", "island crew punto es", text, flags=re.I)
    return re.sub(r"\b(?:www\.)?islandcrew\.com\b", "island crew punto com", text, flags=re.I)


def synth_wav(text: str, path: Path, rate: int = 8000, lang: str = "es", voice: Optional[str] = None) -> Path:

    text = say_domains(text)
    if _neural(voice):
        try:
            from . import neuralvoice
            pcm = neuralvoice.to_pcm16(_neural_audio(text, voice, lang, rate))
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm)
            return path
        except Exception:  # noqa: BLE001 — si falla la voz neuronal, habla la de macOS
            pass
    if not tts_available():
        raise RuntimeError("Síntesis de voz no disponible en este sistema")
    if IS_WIN:
        return _win_wav(text, path, rate, lang, parse_spec(voice)[1])
    args = ["say"]
    v = pick_voice(lang, voice)
    if v:
        args += ["-v", v]
    rate_wpm = parse_spec(voice)[1]
    if rate_wpm:
        args += ["-r", str(rate_wpm)]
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


# ---- Reconocimiento en la GPU (MLX): proceso auxiliar con su propio entorno (en el T5 EVO). Medido: ≈210 ms/frase frente a ≈730-1000 ms en CPU.
# Si no existe, falla o tarda de más, se usa faster-whisper como siempre (nunca se queda sin reconocimiento).
MLX_PY = os.environ.get("ICO_MLX_PY", "/Volumes/T5 EVO/IslandCrew/mlx_stt/venv/bin/python")
_mlx = {"proc": None, "off": False}
_mlx_lock = threading.Lock()


def _mlx_start():
    import subprocess
    env = dict(os.environ, HF_HOME=os.environ.get("ICO_MLX_HF", "/Volumes/T5 EVO/IslandCrew/mlx_stt/hf"), HF_HUB_OFFLINE="1")
    script = str(Path(__file__).resolve().parents[2] / "scripts" / "mlx_stt_worker.py")
    p = subprocess.Popen([MLX_PY, script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
    import select
    r, _, _ = select.select([p.stdout], [], [], 90)  # carga del modelo
    if not r or '"ready"' not in p.stdout.readline():
        p.kill()
        raise RuntimeError("el reconocedor MLX no arrancó")
    return p


def _mlx_transcribe(a16) -> Optional[list]:
    """Devuelve segmentos o None (→ se usa faster-whisper). a16: float32 a 16 kHz."""
    if _mlx["off"] or not os.path.exists(MLX_PY) or os.environ.get("ICO_STT_BACKEND") == "faster":
        return None
    import json, select, tempfile, types
    try:
        with _mlx_lock:
            if _mlx["proc"] is None or _mlx["proc"].poll() is not None:
                _mlx["proc"] = _mlx_start()
            p = _mlx["proc"]
            with tempfile.NamedTemporaryFile(suffix=".f32", delete=False) as f:
                a16.astype("float32").tofile(f)
                path = f.name
            try:
                p.stdin.write(json.dumps({"path": path, "lang": STT_LANG}) + "\n"); p.stdin.flush()
                r, _, _ = select.select([p.stdout], [], [], 20)
                if not r:
                    p.kill(); _mlx["proc"] = None
                    return None
                out = json.loads(p.stdout.readline())
            finally:
                try:
                    os.unlink(path)
                except OSError:
                    pass
        if out.get("error"):
            return None
        return [types.SimpleNamespace(**s) for s in out["segments"]]
    except Exception:  # noqa: BLE001
        _mlx["off"] = True  # no se reintenta en cada turno: se usa el reconocedor de CPU
        return None


_BRAND_RE = re.compile(r"\b(?:ai?s?l?an|ais?an|is?lan|isan|ailan|aid[aá]n|aidan|ail[aá]nd|island|la isla en el|de ahí la han|isla en)\s*(?:krius|kruz|criu|ancrio|ancr[ií]o|cri[oó]|cr[uú]|krew|crew|cr[eé]|cru|criado|criaron|cr[ií]o|criar)\b", re.I)


def fix_brand(text: str) -> str:
    """El nombre de la marca dicho a la española («Ailan Criu», «Isan Criu»…) se escribe como es: Island Crew."""
    if text and re.search(r"amara\.org|^\W*subt[ií]tulos|^\W*¡?suscr[ií]be(?:te)?\b|^\W*gracias por ver\b", text.strip(), re.I):
        return ""  # frases que el reconocedor se inventa con ruido o eco (no las dijo nadie)
    text = re.sub(r"\b(vuestra|su|la|tu|de la|nuestra)\s+(huevo|güeb|gueb|wep|güe|web)\b", lambda m: m.group(1) + " web", text or "", flags=re.I) if text else text
    if text:  # correos dictados: «arroba» → @, dominios mal oídos → gmail, «punto com» → .com
        text = re.sub(r"\s*(?:arr?o[bv]a[sz]?|a roba)\s*", "@", text, flags=re.I)
        text = re.sub(r"@\s*(?:hmail|shmail|ximei|ximail|jimeil|gimei|yimeil|gemeil|g mail|gmeil|gmai|imei|jmail)\b", "@gmail", text, flags=re.I)
        text = re.sub(r"(?<=\w)\s+punto\s+(com|es|net|org)\b", r".\1", text, flags=re.I) if "@" in text else text
        text = re.sub(r"(?<=\w)\s+punto\s+(?=\w)", ".", text, flags=re.I) if "@" in text else text
    text = re.sub(r"\b(?:el |la )?ancr[ií]o\b", "Island Crew", text, flags=re.I) if text else text
    return _BRAND_RE.sub("Island Crew", text or "") if text else text

_cstt = {"off_until": 0.0}


def _cloud_stt(a16) -> Optional[str]:
    """Reconocimiento en la nube (Groq whisper-large-v3-turbo, gratis): mucho más preciso en español que el modelo pequeño local.
    Sale el audio de ESE turno (no se guarda). Devuelve None si no hay clave, no hay internet o se agotó el límite: entonces se usa el local."""
    import io, json as _json, types
    import numpy as np
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key or time.time() < _cstt["off_until"] or os.environ.get("ICO_CLOUD_STT", "1") == "0":
        return None
    try:
        import httpx
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
            w.writeframes((np.clip(a16, -1, 1) * 32767).astype("<i2").tobytes())
        r = httpx.post("https://api.groq.com/openai/v1/audio/transcriptions", headers={"Authorization": f"Bearer {key}"},
                       files={"file": ("turn.wav", buf.getvalue(), "audio/wav")},
                       data={"model": "whisper-large-v3-turbo", "response_format": "verbose_json", "temperature": "0"},
                       timeout=httpx.Timeout(5.0, connect=2.0))
        if r.status_code == 429:
            _cstt["off_until"] = time.time() + 30
            return None
        if r.status_code >= 400:
            return None
        segs = [types.SimpleNamespace(text=x.get("text", ""), avg_logprob=x.get("avg_logprob", 0.0), no_speech_prob=x.get("no_speech_prob", 0.0))
                for x in (r.json().get("segments") or [])]
        det = (r.json().get("language") or "").lower()
        _cstt["lang"] = {"spanish": "es", "english": "en", "german": "de"}.get(det, det[:2]) if det else None
        if _cstt["lang"] not in ("es", "en", "de") or (_cstt["lang"] != "es" and len(_clean_segments(segs).split()) < 3):  # idioma raro o frase muy corta en otro idioma = casi siempre ruido o español mal oído: se reconoce como español
            _cstt["lang"] = "es"
            r2 = httpx.post("https://api.groq.com/openai/v1/audio/transcriptions", headers={"Authorization": f"Bearer {key}"},
                            files={"file": ("turn.wav", buf.getvalue(), "audio/wav")},
                            data={"model": "whisper-large-v3-turbo", "language": "es", "response_format": "verbose_json", "temperature": "0"},
                            timeout=httpx.Timeout(5.0, connect=2.0))
            if r2.status_code < 400:
                segs = [types.SimpleNamespace(text=x.get("text", ""), avg_logprob=x.get("avg_logprob", 0.0), no_speech_prob=x.get("no_speech_prob", 0.0))
                        for x in (r2.json().get("segments") or [])]
        return _clean_segments(segs)
    except Exception:  # noqa: BLE001
        _cstt["off_until"] = time.time() + 10
        return None


def transcribe_pcm(pcm8k: bytes, language: Optional[str] = None) -> Dict[str, Any]:
    """Reconoce voz de audio telefónico (PCM 16 bits, 8 kHz)."""
    if not stt_available():
        raise RuntimeError("Reconocimiento de voz no instalado. Ejecuta scripts/install_voice.sh")
    import numpy as np
    a = np.frombuffer(pcm8k, dtype="<i2").astype("float32") / 32768.0
    a = _prep_audio(a)
    if a.size == 0:
        return {"text": "", "language": language, "latency_s": 0}
    x = np.arange(a.size * 2) / 2.0
    a16 = np.interp(x, np.arange(a.size), a).astype("float32")
    t0 = time.time()
    ctext = _cloud_stt(a16)
    if ctext is not None:
        ctext = fix_brand(ctext)
        if ctext or float(np.sqrt((a16 ** 2).mean())) < 0.04:
            return {"text": ctext, "language": language or _cstt.get("lang") or STT_LANG, "latency_s": round(time.time() - t0, 2), "backend": "groq"}
    msegs = _mlx_transcribe(a16)
    if msegs is not None:
        mtext = _clean_segments(msegs)
        if not any(ch.isalnum() for ch in mtext):  # solo signos (p. ej. «¡¡¡¡¡»): ruido, no palabras
            mtext = ""
        # la GPU a veces devuelve vacío con voz clara (frases cortas): si hay voz de verdad, se reconoce con el motor de siempre
        if mtext or float(np.sqrt((a16 ** 2).mean())) < 0.04:
            return {"text": fix_brand(mtext), "language": language or STT_LANG, "latency_s": round(time.time() - t0, 2), "backend": "mlx"}
    model = _whisper_model()
    with _stt_lock:  # un único modelo compartido: las llamadas simultáneas se turnan
        segs, info = model.transcribe(a16, language=language or STT_LANG, **_STT_KW)
        text = fix_brand(_clean_segments(segs))
    return {"text": text, "language": info.language, "latency_s": round(time.time() - t0, 2), "backend": "faster-whisper"}
