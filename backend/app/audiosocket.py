"""Servidor AudioSocket: recibe el audio real de cada llamada de Asterisk y devuelve la voz de la IA.

Protocolo AudioSocket (Asterisk): tramas [tipo:1][longitud:2 big-endian][datos]
  0x00 colgar · 0x01 UUID (16 bytes) · 0x03 DTMF (1 byte) · 0x10 audio PCM 16 bits 8 kHz mono · 0xff error

Canal de audio → detección de voz (VAD) → reconocimiento (faster-whisper) → agente IA (Ollama)
→ texto → síntesis (voces de macOS) → audio de vuelta a la llamada. Cada conexión es una sesión aislada.
"""
import asyncio
import collections
import os
import struct
import time
import uuid as uuidlib
from typing import Awaitable, Callable, Dict, Optional

from . import agents, brand, config, db, events, phone, voice

KIND_HANGUP, KIND_UUID, KIND_DTMF, KIND_AUDIO, KIND_ERROR = 0x00, 0x01, 0x03, 0x10, 0xFF
FRAME_BYTES, FRAME_S = 320, 0.02  # 20 ms a 8 kHz, 16 bits

# Puntos de inyección (las pruebas automáticas sustituyen STT/TTS; en el Mac son los reales)
stt_fn: Callable[[bytes, Optional[str]], Dict] = voice.transcribe_pcm
tts_fn: Callable[[str, str, Optional[str]], bytes] = lambda text, lang, v: voice.synth_pcm(text, lang, v)

_server: Optional[asyncio.base_events.Server] = None
_sessions: Dict[str, "Session"] = {}


def _diag_dir(call_id: Optional[str]):
    """Diagnóstico TEMPORAL de audio: solo si existe el archivo data/DIAG_AUDIO. Guarda audio de UNA llamada de prueba en data/diag_audio/
    y borra automáticamente lo que tenga más de 3 horas. No es grabación permanente de llamadas."""
    import shutil
    from pathlib import Path
    try:  # el diagnóstico NUNCA puede tumbar una llamada
        flag = Path(config.DATA_DIR) / "DIAG_AUDIO"
        if not flag.exists() or not call_id:
            return None
        root = Path(config.DATA_DIR) / "diag_audio_tmp"
        root.mkdir(parents=True, exist_ok=True)
        for d in root.iterdir():
            if d.is_dir() and time.time() - d.stat().st_mtime > 3 * 3600:
                shutil.rmtree(d, ignore_errors=True)
        d = root / call_id
        d.mkdir(exist_ok=True)
        return d
    except Exception as e:  # noqa: BLE001
        events.emit("call.diag_error", details=f"diagnóstico desactivado: {e}", outcome="error")
        return None


# Eco acústico medido (CALL-2026-00068, Telefon en el mismo Mac): la voz de Maya vuelve al micrófono a ≈ −18 dB (0,12) con ≈280 ms de retardo.
# Se usa su propia salida como referencia: mientras suena (y 1 s después) el umbral de voz sube por encima del eco esperado. Una persona que
# habla o interrumpe (nivel normal 2.000-4.000) lo supera de sobra, así que el barge-in se mantiene. No se silencia el micrófono.
ECHO_GAIN, ECHO_MARGIN, ECHO_WINDOW_S, STARTUP_S = 0.2, 1.8, 1.0, 3.0
END_SILENCE_FRAMES = int(os.environ.get("ICO_END_SILENCE_FRAMES", "32"))  # 32 × 20 ms = 0,64 s de silencio = fin de turno (antes 0,9 s)


def speech_threshold(noise: float, speaking: bool, echo_ref: float) -> float:
    thr = max(350.0, noise * 3.5) if speaking else max(300.0, noise * 2.5)
    return max(thr, ECHO_GAIN * ECHO_MARGIN * echo_ref + 150.0) if echo_ref > 0 else thr


def frame(kind: int, payload: bytes = b"") -> bytes:
    return struct.pack(">BH", kind, len(payload)) + payload


async def read_frame(reader: asyncio.StreamReader):
    hdr = await reader.readexactly(3)
    kind, n = struct.unpack(">BH", hdr)
    data = await reader.readexactly(n) if n else b""
    return kind, data


HP_A = 0.79  # corte ≈ 300 Hz a 8 kHz: la banda telefónica empieza ahí; por debajo solo hay retumbos/soplidos del micrófono


class HighPass:
    """Quita los graves (soplidos, golpes, vibración) antes de medir el nivel: sin esto cuentan como «voz» y abren turnos falsos de 10 s."""
    def __init__(self) -> None:
        self.px = [0, 0]
        self.py = [0.0, 0.0]

    def level(self, pcm: bytes) -> float:
        import numpy as np
        x = np.frombuffer(pcm[: len(pcm) - len(pcm) % 2], dtype="<i2").astype("float64")
        if not x.size:
            return 0.0
        for k in range(2):
            y = np.empty_like(x)
            px, py = self.px[k], self.py[k]
            for i in range(x.size):
                py = HP_A * (py + x[i] - px)
                px = x[i]
                y[i] = py
            self.px[k], self.py[k] = px, py
            x = y
        return float(np.sqrt(np.mean(x * x)))


def rms(pcm: bytes) -> float:
    import numpy as np
    a = np.frombuffer(pcm[: len(pcm) - len(pcm) % 2], dtype="<i2").astype("float32")
    return float(np.sqrt(np.mean(a * a))) if a.size else 0.0


class Session:
    def __init__(self, uid: str, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.uuid, self.reader, self.writer = uid, reader, writer
        self.call = phone.by_uuid(uid)
        self.call_id = self.call["id"] if self.call else None
        self.speaking: Optional[asyncio.Task] = None
        self.noise = 80.0
        self.preroll = []  # últimos 0,3 s: así no se pierde el principio de la primera palabra
        self.queued = bytearray()  # lo que se dice mientras la IA aún está pensando o respondiendo
        self.closed = False
        self.started = time.time()
        self.last_activity = time.time()
        self.prompts = 0
        self.epoch = 0  # sube cada vez que el llamante toma la palabra: lo que Maya iba a decir de un turno anterior queda obsoleto
        self.out_hist = collections.deque(maxlen=400)  # (instante de envío, nivel RMS) de lo que Maya reproduce: referencia de eco
        self.diag = _diag_dir(self.call_id)
        self.in_log, self.out_log, self.vad_log, self.turn_log, self.turn_n = [], [], [], [], 0
        self.end_reason = "conexión cerrada"

    # ---------- diagnóstico temporal ----------
    @staticmethod
    def _wav(path, pcm: bytes) -> None:
        import wave
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(pcm)

    def _diag_dump(self) -> None:
        import json
        import numpy as np
        t_start = self.started
        t_end = time.time()
        n = int((t_end - t_start) * 8000) + 8000
        for name, log in (("in", self.in_log), ("out", self.out_log)):
            a = np.zeros(n, dtype="<i2")
            for t, chunk in log:
                i = int((t - t_start) * 8000)
                x = np.frombuffer(chunk[: len(chunk) - len(chunk) % 2], dtype="<i2")
                if 0 <= i and i + x.size <= n:
                    a[i:i + x.size] = x
            self._wav(self.diag / f"{name}_timeline.wav", a.tobytes())
        (self.diag / "vad.json").write_text(json.dumps({"t_start": t_start, "vad": self.vad_log, "turns": self.turn_log,
                                                         "end_reason": self.end_reason, "llm_trace": list(__import__("app.llm", fromlist=["TRACE"]).TRACE)[-6:]}, default=str))

    # ---------- salida de audio ----------
    async def _send_pcm(self, pcm: bytes) -> None:
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        for i in range(0, len(pcm), FRAME_BYTES):
            chunk = pcm[i:i + FRAME_BYTES]
            if len(chunk) < FRAME_BYTES:
                chunk += b"\x00" * (FRAME_BYTES - len(chunk))
            self.writer.write(frame(KIND_AUDIO, chunk))
            self.out_hist.append((time.time(), rms(chunk)))
            if self.diag is not None:
                self.out_log.append((time.time(), chunk))
            await self.writer.drain()
            k = i // FRAME_BYTES + 1
            delay = t0 + k * FRAME_S - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)

    async def speak(self, text: str, wait: bool = True, ep: Optional[int] = None) -> None:
        if ep is not None and ep != self.epoch:  # el llamante interrumpió: esta frase ya no toca
            return
        c = phone._call(self.call_id)
        a = agents.get(c["agent_id"])
        lang = (c["language"] or (a["language"] if a else "es") or "es")[:2]
        t0 = time.time()
        try:
            pcm = await asyncio.to_thread(tts_fn, text, lang, phone.voice_spec(a))
        except Exception as e:  # noqa: BLE001
            events.emit("call.tts_error", details={"call": self.call_id, "error": str(e)}, outcome="error")
            return
        phone.set_metric(self.call_id, "tts_ms", round((time.time() - t0) * 1000))
        if ep is not None and ep != self.epoch:  # interrumpió mientras se sintetizaba la voz
            return
        self.speaking = asyncio.create_task(self._send_pcm(pcm))
        if wait:
            try:
                await self.speaking
            except asyncio.CancelledError:
                pass
        self.last_activity = time.time()

    def barge_in(self) -> None:
        self.epoch += 1
        if self.speaking and not self.speaking.done():
            self.speaking.cancel()
            if self.diag is not None:
                self.vad_log.append((time.time(), "BARGE_IN"))
            events.emit("call.barge_in", details={"call": self.call_id})

    async def speak_pending(self) -> None:
        c = phone._call(self.call_id)
        spoken = int(c["metrics"].get("spoken", 0))
        pending = [x for x in c["transcript"][spoken:] if x["who"] not in ("caller", "system")]
        phone.set_metric(self.call_id, "spoken", len(c["transcript"]))
        for x in pending:
            await self.speak(x["text"])

    async def finish(self, next_ext: Optional[str] = None) -> None:
        if next_ext is not None:
            db.execute("UPDATE calls SET next_ext=? WHERE id=?", (next_ext, self.call_id))
        if self.speaking and not self.speaking.done():
            try:
                await self.speaking
            except asyncio.CancelledError:
                pass
        try:
            self.writer.write(frame(KIND_HANGUP))
            await self.writer.drain()
        except (ConnectionError, RuntimeError):
            pass
        self.closed = True

    # ---------- conversación ----------
    async def turn(self, pcm: bytes, t_end: float) -> None:
        t0 = time.time()
        ep = self.epoch
        self.turn_n += 1
        n = self.turn_n
        if self.diag is not None:
            self._wav(self.diag / f"turn{n}_stt_input.wav", pcm)
        try:
            stt = await asyncio.to_thread(stt_fn, pcm, None)
        except Exception as e:  # noqa: BLE001
            events.emit("call.stt_error", details={"call": self.call_id, "error": str(e)}, outcome="error")
            await self.speak("Lo siento, ahora mismo no puedo entender el audio. Te paso al buzón para que dejes tu mensaje.")
            await self.finish("vm")
            return
        phone.set_metric(self.call_id, "stt_ms", round((time.time() - t0) * 1000))
        text = (stt.get("text") or "").strip()
        if self.diag is not None:
            self.turn_log.append({"turn": n, "t": t0, "stt_text": text, "lang": stt.get("language"), "stt_s": stt.get("latency_s"),
                                  "secs": round(len(pcm) / 16000, 2)})
        if len(text) < 2:
            return
        if stt.get("language"):
            db.execute("UPDATE calls SET language=? WHERE id=?", (stt["language"], self.call_id))
        async def _interim(t: str) -> None:  # se dice mientras se consulta a otro especialista
            await self.speak(t, wait=False, ep=ep)
        first_at: Dict[str, float] = {}

        async def _first(s1: str) -> None:  # primera frase de la respuesta: se dice mientras la IA termina el resto
            first_at["t"] = time.time()
            await self.speak(s1, wait=False, ep=ep)
        t_say0 = time.time()
        res = await phone.say(self.call_id, text, interim=_interim, speak_first=_first)
        if self.diag is not None:
            self.turn_log.append({"turn": n, "say_start": t_say0, "say_end": time.time(), "first_audio_at": first_at.get("t"),
                                  "reply": res.get("reply")})
        c = phone._call(self.call_id)
        # la respuesta se dice ahora; lo que venga detrás (saludo del compañero tras transferir) queda pendiente
        idx = max((i for i, x in enumerate(c["transcript"]) if x["who"] not in ("caller", "system") and x["text"] == res["reply"]),
                  default=len(c["transcript"]) - 1)
        phone.set_metric(self.call_id, "spoken", idx + 1)
        if self.speaking and not self.speaking.done():  # termina la frase de espera antes de responder
            try:
                await self.speaking
            except asyncio.CancelledError:
                pass
        t_reply = first_at.get("t") or time.time()
        rest = res["reply"]
        if res.get("spoken_prefix"):
            rest = rest[len(res["spoken_prefix"]):].strip()
        if rest:
            await self.speak(rest, wait=False, ep=ep)
        phone.set_metric(self.call_id, "turn_ms", round((t_reply - t_end) * 1000))
        if res.get("next"):
            await self.finish(res["next"])
        elif res.get("end") and ep == self.epoch:  # si el llamante interrumpió, no se cuelga a mitad de conversación
            await self.finish("")
        elif self.speaking:
            try:
                await self.speaking
            except asyncio.CancelledError:
                pass
        self.last_activity = time.time()

    async def run(self) -> None:
        if not self.call or self.call["status"] != "ACTIVE":
            await self.finish()
            return
        _sessions[self.uuid] = self
        events.emit("call.audio_connected", details={"call": self.call_id, "uuid": self.uuid})
        await self.speak_pending()
        voiced, silent, buf, in_speech, peak = 0, 0, bytearray(), False, 0.0
        hp = HighPass()
        max_s = db.setting_int("call_max_minutes") * 60
        turn_task: Optional[asyncio.Task] = None
        while not self.closed:
            try:
                kind, data = await asyncio.wait_for(read_frame(self.reader), timeout=0.5)
            except asyncio.TimeoutError:
                kind, data = None, b""
            except (asyncio.IncompleteReadError, ConnectionError):
                self.end_reason = "conexión de audio cerrada por Asterisk"
                break
            if kind == KIND_HANGUP or kind == KIND_ERROR:
                self.end_reason = "Asterisk/llamante colgó (trama HANGUP)" if kind == KIND_HANGUP else "error de audio (trama ERROR)"
                break
            if kind == KIND_DTMF and data:
                digit = data[:1].decode(errors="ignore")
                phone._add(self.call_id, "system", f"Tecla pulsada: {digit}", phone._call(self.call_id)["extension"])
                if digit == "0":
                    self.barge_in()
                    await self.speak("De acuerdo, te paso con una persona del equipo.")
                    phone.transfer_owner(self.call_id, "El llamante pulsó 0 para hablar con una persona")
                    await self.finish("0")
                continue
            now = time.time()
            if kind == KIND_AUDIO and data:
                level = hp.level(data)
                raw_level = rms(data)
                if raw_level > 0 and level < 0.3 * raw_level:  # >90 % de la energía son graves (≈95 Hz): zumbido/retumbo, no voz (la voz medida da 0,4–0,6; el zumbido 0,1–0,2)
                    level = 0.0
                busy_turn = turn_task is not None and not turn_task.done()
                speaking = self.speaking is not None and not self.speaking.done()
                # el micrófono del llamante llega retrasado y a veces en ráfaga al empezar: al principio se mira todo lo reproducido desde el inicio
                w = max(ECHO_WINDOW_S, now - self.started) if now - self.started < STARTUP_S else ECHO_WINDOW_S
                echo_ref = max((r for t, r in self.out_hist if now - t <= w), default=0.0)
                thr = speech_threshold(self.noise, speaking, echo_ref)
                if self.diag is not None:
                    self.in_log.append((now, data))
                    self.vad_log.append((now, round(level), round(thr), int(speaking), voiced, int(in_speech)))
                if in_speech:  # el fin de frase se mide contra la voz de ESTA frase: el ruido medio (≈¼ de la voz) ya cuenta como silencio
                    peak = max(level, peak * 0.995)
                    quiet_floor = max(thr, 0.22 * peak)
                else:
                    peak, quiet_floor = 0.0, thr
                if level > quiet_floor:
                    voiced += 1
                    silent = 0
                elif level > thr:
                    silent += 1  # sobre el umbral de inicio pero muy por debajo de la voz: ruido, no habla
                else:
                    silent += 1
                    voiced = max(0, voiced - 1)
                    if not in_speech and echo_ref < 500:  # con Maya sonando el nivel de entrada es sobre todo su eco: no cuenta como ruido de fondo
                        self.noise = 0.95 * self.noise + 0.05 * level
                if not in_speech:
                    self.preroll.append(data)
                    self.preroll = self.preroll[-15:]
                if not in_speech and voiced >= (8 if speaking else 3):
                    in_speech = True
                    if speaking:
                        self.barge_in()
                    elif busy_turn:
                        self.epoch += 1  # habla mientras Maya aún preparaba la respuesta: esa respuesta ya no se dirá
                    buf = bytearray(b"".join(self.preroll))
                if in_speech:
                    buf += data
                    long_enough = len(buf) >= FRAME_BYTES * 15
                    if (silent >= END_SILENCE_FRAMES and long_enough) or len(buf) >= FRAME_BYTES * 50 * 15:
                        in_speech, voiced, silent = False, 0, 0
                        self.last_activity = now
                        if busy_turn:  # no se pierde: se guarda y se atiende justo después
                            self.queued += buf
                        else:
                            turn_task = asyncio.create_task(self.turn(bytes(self.queued + buf), now))
                            self.queued = bytearray()
                        buf = bytearray()
                    elif silent >= 60:
                        in_speech, buf = False, bytearray()
            if self.queued and not (turn_task is not None and not turn_task.done()) and not in_speech:
                turn_task = asyncio.create_task(self.turn(bytes(self.queued), now))
                self.queued = bytearray()
            # silencio prolongado o duración máxima
            idle = (turn_task is None or turn_task.done()) and (self.speaking is None or self.speaking.done()) and not in_speech
            if idle and now - self.last_activity > 12:
                self.prompts += 1
                if self.prompts >= 3:
                    await self.speak("Como no te oigo, voy a finalizar la llamada. Gracias por llamar a " + brand.name() + ".")
                    await self.finish("")
                else:
                    await self.speak("¿Sigues ahí? Te escucho.")
            if max_s and now - self.started > max_s and idle:
                await self.speak("Hemos llegado al tiempo máximo de la llamada. He tomado nota de todo. Gracias por llamar.")
                await self.finish("")
        if turn_task and not turn_task.done():
            try:
                await asyncio.wait_for(turn_task, timeout=60)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001
                pass
        _sessions.pop(self.uuid, None)
        c = phone._call(self.call_id)
        if c["status"] == "ACTIVE" and not c["next_ext"] and not self.closed:
            phone.end(self.call_id, "Colgada por el llamante")
        try:
            self.writer.close()
        except Exception:  # noqa: BLE001
            pass
        if self.diag is not None:
            try:
                self._diag_dump()
            except Exception as e:  # noqa: BLE001
                events.emit("call.diag_error", details=str(e), outcome="error")
        events.emit("call.audio_closed", details={"call": self.call_id, "why": self.end_reason, "closed_by_app": self.closed})


async def _handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    peer = writer.get_extra_info("peername") or ("?",)
    if not (str(peer[0]).startswith(("127.", "192.168.", "10.", "::1", "172."))):
        writer.close()
        return
    try:
        kind, data = await asyncio.wait_for(read_frame(reader), timeout=5)
        if kind != KIND_UUID or len(data) != 16:
            writer.close()
            return
        uid = str(uuidlib.UUID(bytes=data))
        await Session(uid, reader, writer).run()
    except Exception as e:  # noqa: BLE001
        events.emit("call.audio_error", details=str(e), outcome="error")
        try:
            writer.close()
        except Exception:  # noqa: BLE001
            pass


async def start_server(host: str = "127.0.0.1", port: Optional[int] = None) -> None:
    global _server
    _server = await asyncio.start_server(_handle, host, port or config.AUDIOSOCKET_PORT)
    events.emit("pbx.audiosocket_listening", details={"port": port or config.AUDIOSOCKET_PORT})


async def stop_server() -> None:
    if _server:
        _server.close()
        await _server.wait_closed()


def active_sessions() -> int:
    return len(_sessions)
