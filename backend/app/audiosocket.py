"""Servidor AudioSocket: recibe el audio real de cada llamada de Asterisk y devuelve la voz de la IA.

Protocolo AudioSocket (Asterisk): tramas [tipo:1][longitud:2 big-endian][datos]
  0x00 colgar · 0x01 UUID (16 bytes) · 0x03 DTMF (1 byte) · 0x10 audio PCM 16 bits 8 kHz mono · 0xff error

Canal de audio → detección de voz (VAD) → reconocimiento (faster-whisper) → agente IA (Ollama)
→ texto → síntesis (voces de macOS) → audio de vuelta a la llamada. Cada conexión es una sesión aislada.
"""
import asyncio
import struct
import time
import uuid as uuidlib
from typing import Awaitable, Callable, Dict, Optional

from . import agents, config, db, events, phone, voice

KIND_HANGUP, KIND_UUID, KIND_DTMF, KIND_AUDIO, KIND_ERROR = 0x00, 0x01, 0x03, 0x10, 0xFF
FRAME_BYTES, FRAME_S = 320, 0.02  # 20 ms a 8 kHz, 16 bits

# Puntos de inyección (las pruebas automáticas sustituyen STT/TTS; en el Mac son los reales)
stt_fn: Callable[[bytes, Optional[str]], Dict] = voice.transcribe_pcm
tts_fn: Callable[[str, str, Optional[str]], bytes] = lambda text, lang, v: voice.synth_pcm(text, lang, v)

_server: Optional[asyncio.base_events.Server] = None
_sessions: Dict[str, "Session"] = {}


def frame(kind: int, payload: bytes = b"") -> bytes:
    return struct.pack(">BH", kind, len(payload)) + payload


async def read_frame(reader: asyncio.StreamReader):
    hdr = await reader.readexactly(3)
    kind, n = struct.unpack(">BH", hdr)
    data = await reader.readexactly(n) if n else b""
    return kind, data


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
        self.noise = 200.0
        self.closed = False
        self.started = time.time()
        self.last_activity = time.time()
        self.prompts = 0

    # ---------- salida de audio ----------
    async def _send_pcm(self, pcm: bytes) -> None:
        loop = asyncio.get_running_loop()
        t0 = loop.time()
        for i in range(0, len(pcm), FRAME_BYTES):
            chunk = pcm[i:i + FRAME_BYTES]
            if len(chunk) < FRAME_BYTES:
                chunk += b"\x00" * (FRAME_BYTES - len(chunk))
            self.writer.write(frame(KIND_AUDIO, chunk))
            await self.writer.drain()
            k = i // FRAME_BYTES + 1
            delay = t0 + k * FRAME_S - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)

    async def speak(self, text: str, wait: bool = True) -> None:
        c = phone._call(self.call_id)
        a = agents.get(c["agent_id"])
        lang = (c["language"] or (a["language"] if a else "es") or "es")[:2]
        t0 = time.time()
        try:
            pcm = await asyncio.to_thread(tts_fn, text, lang, a["voice"] if a else None)
        except Exception as e:  # noqa: BLE001
            events.emit("call.tts_error", details={"call": self.call_id, "error": str(e)}, outcome="error")
            return
        phone.set_metric(self.call_id, "tts_ms", round((time.time() - t0) * 1000))
        self.speaking = asyncio.create_task(self._send_pcm(pcm))
        if wait:
            try:
                await self.speaking
            except asyncio.CancelledError:
                pass
        self.last_activity = time.time()

    def barge_in(self) -> None:
        if self.speaking and not self.speaking.done():
            self.speaking.cancel()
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
        try:
            stt = await asyncio.to_thread(stt_fn, pcm, None)
        except Exception as e:  # noqa: BLE001
            events.emit("call.stt_error", details={"call": self.call_id, "error": str(e)}, outcome="error")
            await self.speak("Lo siento, ahora mismo no puedo entender el audio. Te paso al buzón para que dejes tu mensaje.")
            await self.finish("vm")
            return
        phone.set_metric(self.call_id, "stt_ms", round((time.time() - t0) * 1000))
        text = (stt.get("text") or "").strip()
        if len(text) < 2:
            return
        if stt.get("language"):
            db.execute("UPDATE calls SET language=? WHERE id=?", (stt["language"], self.call_id))
        res = await phone.say(self.call_id, text)
        c = phone._call(self.call_id)
        # la respuesta se dice ahora; lo que venga detrás (saludo del compañero tras transferir) queda pendiente
        idx = max((i for i, x in enumerate(c["transcript"]) if x["who"] not in ("caller", "system") and x["text"] == res["reply"]),
                  default=len(c["transcript"]) - 1)
        phone.set_metric(self.call_id, "spoken", idx + 1)
        t_reply = time.time()
        await self.speak(res["reply"], wait=False)
        phone.set_metric(self.call_id, "turn_ms", round((t_reply - t_end) * 1000))
        if res.get("next"):
            await self.finish(res["next"])
        elif res.get("end"):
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
        voiced, silent, buf, in_speech = 0, 0, bytearray(), False
        max_s = db.setting_int("call_max_minutes") * 60
        turn_task: Optional[asyncio.Task] = None
        while not self.closed:
            try:
                kind, data = await asyncio.wait_for(read_frame(self.reader), timeout=0.5)
            except asyncio.TimeoutError:
                kind, data = None, b""
            except (asyncio.IncompleteReadError, ConnectionError):
                break
            if kind == KIND_HANGUP or kind == KIND_ERROR:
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
                level = rms(data)
                busy_turn = turn_task is not None and not turn_task.done()
                speaking = self.speaking is not None and not self.speaking.done()
                thr = max(500.0, self.noise * 3.5) if speaking else max(300.0, self.noise * 3.0)
                if level > thr:
                    voiced += 1
                    silent = 0
                else:
                    silent += 1
                    voiced = max(0, voiced - 1)
                    if not in_speech:
                        self.noise = 0.95 * self.noise + 0.05 * level
                if not in_speech and voiced >= (12 if speaking else 3) and not busy_turn:
                    in_speech = True
                    if speaking:
                        self.barge_in()
                    buf = bytearray()
                if in_speech:
                    buf += data
                    long_enough = len(buf) >= FRAME_BYTES * 15
                    if (silent >= 35 and long_enough) or len(buf) >= FRAME_BYTES * 50 * 15:
                        in_speech, voiced, silent = False, 0, 0
                        self.last_activity = now
                        turn_task = asyncio.create_task(self.turn(bytes(buf), now))
                        buf = bytearray()
                    elif silent >= 35:
                        in_speech, buf = False, bytearray()
            # silencio prolongado o duración máxima
            idle = (turn_task is None or turn_task.done()) and (self.speaking is None or self.speaking.done()) and not in_speech
            if idle and now - self.last_activity > 12:
                self.prompts += 1
                if self.prompts >= 3:
                    await self.speak("Como no te oigo, voy a finalizar la llamada. Gracias por llamar a Island Crew.")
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
        events.emit("call.audio_closed", details={"call": self.call_id})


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
