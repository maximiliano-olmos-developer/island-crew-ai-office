import time
from app import db, notify


def test_outbox_sin_smtp_no_finge_envio(client, monkeypatch):
    monkeypatch.delenv("ICO_SMTP_HOST", raising=False)
    oid = notify.queue("t", "a@b.es", "x", "y")
    assert db.one("SELECT status FROM outbox WHERE id=?", (oid,))["status"] == "NO_SMTP"


def test_borrador_cliente_requiere_aprobacion(client):
    oid = notify.draft_client_mail("c@d.es", "Info", "Hola")
    assert db.one("SELECT status FROM outbox WHERE id=?", (oid,))["status"] == "PENDING_APPROVAL"
    notify.reject(oid)
    assert db.one("SELECT status FROM outbox WHERE id=?", (oid,))["status"] == "REJECTED"


def test_cita_no_se_solapa(client):
    t = time.time() + 86400 * 30
    assert notify.book(t, "Ana")["ok"]
    assert not notify.book(t + 600, "Luis")["ok"]


def test_cita_extraida_de_llamada(client):
    import asyncio, json
    from datetime import datetime, timedelta
    from app import llm
    when = (datetime.now() + timedelta(days=40)).replace(hour=11, minute=0, second=0, microsecond=0)
    cid = "call-notify-1"
    db.execute("INSERT INTO calls(id,extension,caller,mode,status,started_at,transcript) VALUES(?,?,?,?,?,?,?)",
               (cid, "100", "x", "SIP", "ENDED", time.time(), json.dumps([{"who": "caller", "text": "quedamos el día elegido a las 11"}])))

    async def fake(model, messages, json_mode, temperature):
        return json.dumps({"when": when.strftime("%Y-%m-%d %H:%M"), "name": "Pepe", "email": None, "topic": "web"})
    old = llm._provider
    llm._provider = fake
    try:
        r = asyncio.run(notify.appointment_from_call(cid))
    finally:
        llm._provider = old
    assert r and r["ok"]
