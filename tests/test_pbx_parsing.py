"""Lectura del estado real de Asterisk (formato de salida de la consola de Asterisk 20) y decisiones de enrutado."""
from app import db, pbx

CONTACTS = """
  Contact:  <Aor/ContactUri..............................> <Hash....> <Status> <RTT(ms)..>
==========================================================================================

  Contact:  1001/sip:1001@192.168.106.1:52344;ob           1d7a6e1a3f Avail        12.345
  Contact:  1002/sip:1002@192.168.106.1:5062               88aa77bb11 Unavail         nan

Objects found: 2
"""
CHANNELS = "PJSIP/1001-00000003!ico-ai!100!9!Up!AudioSocket!a1b2,192.168.5.2:9092!1001!!!3!42!!1700000000.7\n"
QUEUES = """dept-200 has 1 calls (max 10) in 'ringall' strategy (0s holdtime, 0s talktime), W:0, C:0, A:0, SL:0.0%, SL2:0.0% within 0s
   Members: 
      PJSIP/1003 (ringinuse disabled) (Not in use) has taken no calls yet
   Callers: 
      1. PJSIP/1002-00000004 (wait: 0:07, prio: 0)

dept-300 has 0 calls (max 10) in 'ringall' strategy (0s holdtime, 0s talktime), W:0, C:0, A:0, SL:0.0%, SL2:0.0% within 0s
   No Members
   No Callers
"""


def test_parse_contacts():
    c = pbx.parse_contacts(CONTACTS)
    assert c["1001"]["state"] == "Avail" and c["1001"]["rtt_ms"] == 12.345
    assert c["1002"]["state"] == "Unavail" and c["1002"]["rtt_ms"] is None
    assert "<Aor" not in c


def test_parse_channels_and_queues():
    ch = pbx.parse_channels(CHANNELS)
    assert ch[0]["app"] == "AudioSocket" and ch[0]["duration_s"] == 42 and ch[0]["state"] == "Up"
    q = pbx.parse_queues(QUEUES)
    assert q[0]["name"] == "dept-200" and q[0]["waiting"] == 1 and q[0]["callers"][0]["wait_s"] == 7
    assert q[0]["members"][0]["iface"] == "PJSIP/1003" and q[1]["members"] == []


def test_route_and_generated_config(client, tmp_path):
    pbx.seed_accounts()
    pbx.save_account("1003", "Ventas humano", ["SALES"])
    pbx._status_cache["data"] = {"endpoints": [{"username": "1003", "registered": True}]}
    db.set_setting("human_hours", "1-7 00:00-23:59")
    assert pbx.route("200") == "QUEUE"         # hay una persona de Ventas conectada y en horario
    assert pbx.route("300") == "AI"            # nadie en Atención al cliente → IA
    assert pbx.route("0") == "OWNER"
    pbx._status_cache["data"] = {"endpoints": []}
    assert pbx.route("200") == "AI"            # la persona se desconecta → IA (nunca se queda sin atender)
    pbx.write_config("TOKEN")
    q = (pbx.CONF_DIR / "queues_ico.conf").read_text()
    assert "[dept-200](ico-queue)\nmember => PJSIP/1003" in q
    acc = (pbx.CONF_DIR / "pjsip_accounts.conf").read_text()
    assert "[1001](ico-endpoint)" in acc and "type=auth" in acc
    g = (pbx.CONF_DIR / "globals.conf").read_text()
    assert "ICO_AS=192.168.5.2:" in g and "ICO_TOKEN=TOKEN" in g
    db.set_setting("human_hours", "1-5 09:00-18:00")


def test_pbx_routes_not_shadowed(client):
    """Las rutas concretas (pruebas, cuentas) no las captura la ruta de control."""
    r = client.post("/api/pbx/accounts", json={"username": "1009", "label": "Prueba rutas", "departments": []})
    assert r.status_code == 200 and r.json()["username"] == "1009"
    assert client.get("/api/pbx/tests").json()["tests"][0]["id"] == "A"
    assert client.post("/api/pbx/control/nada").status_code == 400
