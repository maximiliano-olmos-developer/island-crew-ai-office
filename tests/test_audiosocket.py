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


def test_pbx_status_reports_disconnected_without_asterisk(client):
    st = client.get("/api/pbx/status?force=true").json()
    assert st["state"] in ("NOT_INSTALLED", "DISCONNECTED")
    assert st["state"] != "CONNECTED"
