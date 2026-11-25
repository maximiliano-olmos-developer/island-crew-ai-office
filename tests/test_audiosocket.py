"""Protocolo AudioSocket real por TCP: lo que haría Asterisk con una llamada, sin necesidad de Asterisk."""
import socket
import struct
import threading
import time
import uuid as uuidlib

from conftest import wait_for
from tests_fake_llm import tone
from app import config, db

PORT = config.AUDIOSOCKET_PORT


class FakeAsterisk:
    """Abre la conexión AudioSocket como Asterisk: UUID, audio a tiempo real, DTMF y colgado."""

    def __init__(self, uid):
        self.uid = uid
        self.s = socket.create_connection(("127.0.0.1", PORT), timeout=5)
        self.s.sendall(struct.pack(">BH", 0x01, 16) + uuidlib.UUID(uid).bytes)
        self.frames, self.hangup = 0, False
        self.t = threading.Thread(target=self._rx, daemon=True)
        self.t.start()
        self.last_rx = time.time()

    def _rx(self):
        buf = b""
        try:
            while True:
                d = self.s.recv(4096)
                if not d:
                    break
                buf += d
                while len(buf) >= 3:
                    k, n = struct.unpack(">BH", buf[:3])
                    if len(buf) < 3 + n:
                        break
                    buf = buf[3 + n:]
                    if k == 0x10:
                        self.frames += 1
                        self.last_rx = time.time()
                    elif k == 0x00:
                        self.hangup = True
                        return
        except OSError:
            pass

    def wait_quiet(self, quiet=0.4, timeout=15):
        end = time.time() + timeout
        while time.time() < end:
            if self.hangup or (self.frames and time.time() - self.last_rx > quiet):
                return
            time.sleep(0.05)

    def say(self, amplitude, seconds=1.0):
        pcm = tone(amplitude, seconds) + b"\x00" * (8000 * 2)  # voz + 1 s de silencio
        for i in range(0, len(pcm), 320):
            self.s.sendall(struct.pack(">BH", 0x10, 320) + pcm[i:i + 320].ljust(320, b"\x00"))
            time.sleep(0.004)

    def dtmf(self, d):
        self.s.sendall(struct.pack(">BH", 0x03, 1) + d.encode())

    def close(self):
        try:
            self.s.sendall(struct.pack(">BH", 0x00, 0))
        except OSError:
            pass
        self.s.close()


def reg(client, uid, ext, cid="1001"):
    return client.get(f"/api/pbx/register?uuid={uid}&ext={ext}&cid={cid}&name=Prueba").text


def call_of(uid):
    return db.one("SELECT * FROM calls WHERE uuid=?", (uid,))


def test_audio_call_transfer_and_context(client):
    uid = str(uuidlib.uuid4())
    assert reg(client, uid, "100") in ("OK", "REC")
    fa = FakeAsterisk(uid)
    fa.wait_quiet()
    assert fa.frames > 10, "el llamante debe oír el saludo"
    greet_frames = fa.frames
    fa.say(1000)  # «llamo por una factura» → Recepción transfiere a Administración
    wait_for(lambda: fa.hangup, timeout=20)
    assert fa.frames > greet_frames, "debe oír la respuesta antes de la transferencia"
    nxt = client.get(f"/api/pbx/next?uuid={uid}").text
    assert nxt == "700"
    assert client.get(f"/api/pbx/route?ext=700&uuid={uid}").text == "AI"
    assert reg(client, uid, "700") in ("OK", "REC")
    fb = FakeAsterisk(uid)
    fb.wait_quiet()
    assert fb.frames > 10, "Administración saluda con el contexto"
    fb.close()
    client.get(f"/api/pbx/hangup?uuid={uid}&cause=16")
    c = wait_for(lambda: (lambda r: r if r and r["status"] == "ENDED" else None)(call_of(uid)))
    assert c["extension"] == "700" and "factura" in (c["context"] or "")
    assert c["caller_number"] == "1001" and c["direction"] == "INTERNAL"
    assert '"turn_ms"' in c["metrics"] and '"tts_ms"' in c["metrics"]


def test_concurrent_calls_are_isolated(client):
    uids = [str(uuidlib.uuid4()) for _ in range(2)]
    for u in uids:
        assert reg(client, u, "100", cid="1002") in ("OK", "REC")
    third = str(uuidlib.uuid4())
    assert reg(client, third, "100", cid="1003") == "BUSY"  # límite medido: 2 llamadas IA a la vez
    socks = [FakeAsterisk(u) for u in uids]
    for s in socks:
        s.wait_quiet()
    th = [threading.Thread(target=s.say, args=(amp,)) for s, amp in zip(socks, (2000, 3000))]
    [t.start() for t in th]
    [t.join() for t in th]

    def heard(u):
        c = call_of(u)
        return [x for x in __import__("json").loads(c["transcript"]) if x["who"] == "caller"]
    wait_for(lambda: heard(uids[0]) and heard(uids[1]), timeout=20)
    assert "información" in heard(uids[0])[0]["text"] and "pedido" in heard(uids[1])[0]["text"]
    for s in socks:
        s.close()
    for u in uids:
        client.get(f"/api/pbx/hangup?uuid={u}")
    assert reg(client, third, "100", cid="1003") in ("OK", "REC")  # sale de la cola al quedar hueco
    q = call_of(third)
    assert q["status"] == "ACTIVE" and q["queue_wait_s"] >= 0
    client.get(f"/api/pbx/hangup?uuid={third}")


def test_dtmf_zero_goes_to_a_person(client):
    uid = str(uuidlib.uuid4())
    reg(client, uid, "100")
    fa = FakeAsterisk(uid)
    fa.wait_quiet()
    fa.dtmf("0")
    wait_for(lambda: fa.hangup, timeout=10)
    assert client.get(f"/api/pbx/next?uuid={uid}").text == "0"
    assert call_of(uid)["outcome"] == "HUMAN"
    client.get(f"/api/pbx/hangup?uuid={uid}")


def test_ai_down_never_silent(client):
    db.set_setting("llm_force_offline", "1")
    try:
        uid = str(uuidlib.uuid4())
        reg(client, uid, "100")
        fa = FakeAsterisk(uid)
        fa.wait_quiet()
        before = fa.frames
        fa.say(2000)
        wait_for(lambda: "problema técnico" in (call_of(uid)["transcript"] or ""), timeout=15)
        fa.wait_quiet()
        assert fa.frames > before, "el llamante oye la disculpa"
        assert call_of(uid)["task_id"]
        assert db.one("SELECT * FROM callbacks WHERE call_id=?", (call_of(uid)["id"],))["status"] in ("REQUESTED", "ASSIGNED")
        fa.close()
        client.get(f"/api/pbx/hangup?uuid={uid}")
    finally:
        db.set_setting("llm_force_offline", "0")


def test_unknown_uuid_rejected_and_calls_disabled(client):
    fa = FakeAsterisk(str(uuidlib.uuid4()))
    wait_for(lambda: fa.hangup, timeout=5)
    db.set_setting("calls_enabled", "0")
    try:
        assert reg(client, str(uuidlib.uuid4()), "100") == "MSG"
    finally:
        db.set_setting("calls_enabled", "1")
    from fastapi.testclient import TestClient
    from app import main
    assert TestClient(main.app).get("/api/pbx/register?uuid=x&ext=100").status_code == 401  # sin clave no hay acceso


def _pbx_env(monkeypatch, installed, asterisk_up):
    """Estado de Asterisk simulado: no depende de lo que haya instalado/encendido en el Mac que ejecuta los tests."""
    from app import pbx
    async def fake_rx(cmd):
        if not asterisk_up:
            return False, ""
        return True, {"core show version": "Asterisk 20.9.0 built by x", "core show uptime seconds": "System uptime: 42", "module show like audiosocket": "app_audiosocket",
                      "pjsip show contacts": "", "core show channels concise": "", "queue show": ""}.get(cmd, "")
    async def fake_vm_ip(): return "192.168.64.2" if installed["colima"] else None
    async def fake_run(args, timeout=6): return 0, '{"ok":true}'
    monkeypatch.setattr(pbx, "installed", lambda: installed); monkeypatch.setattr(pbx, "rx", fake_rx)
    monkeypatch.setattr(pbx, "vm_ip", fake_vm_ip); monkeypatch.setattr(pbx, "_run", fake_run)
    return pbx


def test_pbx_status_not_installed(client, monkeypatch):
    _pbx_env(monkeypatch, {"colima": False, "docker": False}, False)
    st = client.get("/api/pbx/status?force=true").json()
    assert st["state"] == "NOT_INSTALLED"


def test_pbx_status_reports_disconnected_without_asterisk(client, monkeypatch):
    _pbx_env(monkeypatch, {"colima": True, "docker": True}, False)
    st = client.get("/api/pbx/status?force=true").json()
    assert st["state"] == "DISCONNECTED" and st["error"]


def test_pbx_status_connected_with_asterisk(client, monkeypatch):
    _pbx_env(monkeypatch, {"colima": True, "docker": True}, True)
    st = client.get("/api/pbx/status?force=true").json()
    assert st["state"] == "CONNECTED" and st["audiosocket"] and st["asterisk_version"].startswith("Asterisk")


def test_tests_can_never_recreate_the_real_asterisk_container():
    import asyncio, pytest
    from app import pbx
    with pytest.raises(RuntimeError):
        asyncio.run(pbx.start("x"))


def test_echo_aware_threshold_blocks_own_echo_but_keeps_barge_in():
    from app import audiosocket as A
    # sin referencia de eco el umbral es el de siempre
    assert A.speech_threshold(80.0, True, 0.0) == 350.0 and A.speech_threshold(80.0, False, 0.0) == 300.0
    # Maya suena a nivel 4000: su eco medido (≈ 0,12 → ~500; ráfaga inicial hasta ~1.060) NO debe contar como voz del llamante
    thr = A.speech_threshold(80.0, True, 4000.0)
    assert thr > 1060
    # una persona hablando o interrumpiendo a volumen normal (2.000-4.000) SÍ lo supera: la interrupción sigue funcionando
    assert 2500 > thr and 3800 > thr
    # tras callar Maya el umbral vuelve a bajar
    assert A.speech_threshold(80.0, False, 0.0) < thr


def test_interrupted_turn_never_speaks_obsolete_reply():
    import asyncio
    from app import audiosocket as A

    class W:
        def __init__(self): self.sent = []
        def write(self, b): self.sent.append(b)
        async def drain(self): pass
        def close(self): pass

    async def go():
        s = A.Session("00000000-0000-0000-0000-000000000000", None, W())
        ep = s.epoch
        s.barge_in()  # el llamante tomó la palabra después de empezar el turno
        await s.speak("esto ya no toca", wait=False, ep=ep)
        assert s.speaking is None and not s.writer.sent
        assert s.epoch == ep + 1
    asyncio.run(go())
