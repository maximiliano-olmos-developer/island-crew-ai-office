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
