"""Acciones de Maya por correo y agenda: resumen al colgar, borradores para clientes (con aprobación del dueño),
citas con invitación .ics, seguimiento diario y cola de «devolver llamada» (nunca se llama solo).
El correo sale por SMTP con credenciales del .env (ICO_SMTP_*). Si no están, todo queda en la bandeja de salida (outbox)
con su estado: nada se pierde ni se finge como enviado."""
import os
import smtplib
import ssl
import time
import uuid
from datetime import datetime, timedelta
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

from . import db, events

FROM = lambda: os.environ.get("ICO_MAIL_FROM", "hola@islandcrew.es")  # noqa: E731
OWNER = lambda: os.environ.get("ICO_MAIL_OWNER", "hola@islandcrew.es")  # noqa: E731

_SQL = """
CREATE TABLE IF NOT EXISTS outbox (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, to_addr TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
    ics TEXT, call_id TEXT, status TEXT NOT NULL, error TEXT, created_at REAL NOT NULL, sent_at REAL);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT, name TEXT, phone TEXT, email TEXT, topic TEXT,
    start_ts REAL NOT NULL, minutes INTEGER NOT NULL DEFAULT 30, status TEXT NOT NULL DEFAULT 'CONFIRMED', created_at REAL NOT NULL);
"""
_ready = False


def ensure() -> None:
    global _ready
    if not _ready:
        db.connect().executescript(_SQL)
        _ready = True


def smtp_configured() -> bool:
    return bool(os.environ.get("ICO_SMTP_HOST") and os.environ.get("ICO_SMTP_USER") and os.environ.get("ICO_SMTP_PASS"))


def _send_smtp(to: str, subject: str, body: str, ics: Optional[str]) -> None:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = f"Island Crew <{FROM()}>", to, subject
    m.set_content(body)
    if ics:
        m.add_attachment(ics.encode(), maintype="text", subtype="calendar", filename="cita.ics", params={"method": "REQUEST"})
    host, port = os.environ["ICO_SMTP_HOST"], int(os.environ.get("ICO_SMTP_PORT", "587"))
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=20) as s:
            s.login(os.environ["ICO_SMTP_USER"], os.environ["ICO_SMTP_PASS"]); s.send_message(m)
    else:
        with smtplib.SMTP(host, port, timeout=20) as s:
            s.starttls(context=ssl.create_default_context())
            s.login(os.environ["ICO_SMTP_USER"], os.environ["ICO_SMTP_PASS"]); s.send_message(m)


def queue(kind: str, to: str, subject: str, body: str, call_id: Optional[str] = None, ics: Optional[str] = None,
          needs_approval: bool = False) -> int:
    """Guarda el correo y, si no necesita aprobación, intenta enviarlo. Devuelve el id de la bandeja de salida."""
    ensure()
    status = "PENDING_APPROVAL" if needs_approval else "QUEUED"
    cur = db.execute("INSERT INTO outbox(kind,to_addr,subject,body,ics,call_id,status,created_at) VALUES(?,?,?,?,?,?,?,?)",
                     (kind, to, subject[:200], body, ics, call_id, status, time.time()))
    oid = int(cur.lastrowid)
    if not needs_approval:
        deliver(oid)
    return oid


def deliver(oid: int) -> Dict[str, Any]:
    ensure()
    r = db.one("SELECT * FROM outbox WHERE id=?", (oid,))
    if not r or r["status"] in ("SENT",):
        return r or {}
    if not smtp_configured():
        db.execute("UPDATE outbox SET status='NO_SMTP', error=? WHERE id=?", ("Faltan ICO_SMTP_HOST/USER/PASS en .env", oid))
        return db.one("SELECT * FROM outbox WHERE id=?", (oid,))
    try:
        _send_smtp(r["to_addr"], r["subject"], r["body"], r["ics"])
        db.execute("UPDATE outbox SET status='SENT', sent_at=?, error=NULL WHERE id=?", (time.time(), oid))
        events.emit("mail.sent", details={"id": oid, "kind": r["kind"]})
    except Exception as e:  # noqa: BLE001
        db.execute("UPDATE outbox SET status='FAILED', error=? WHERE id=?", (str(e)[:300], oid))
        events.emit("mail.error", details={"id": oid, "error": str(e)[:200]}, outcome="warning")
    return db.one("SELECT * FROM outbox WHERE id=?", (oid,))


def approve(oid: int) -> Dict[str, Any]:
    ensure()
    db.execute("UPDATE outbox SET status='QUEUED' WHERE id=? AND status='PENDING_APPROVAL'", (oid,))
    return deliver(oid)


def reject(oid: int) -> None:
    ensure()
    db.execute("UPDATE outbox SET status='REJECTED' WHERE id=? AND status='PENDING_APPROVAL'", (oid,))


def retry_pending() -> int:
    ensure()
    n = 0
    for r in db.query("SELECT id FROM outbox WHERE status IN ('QUEUED','NO_SMTP','FAILED')"):
        if deliver(r["id"]).get("status") == "SENT":
            n += 1
    return n


def outbox(limit: int = 100) -> List[Dict[str, Any]]:
    ensure()
    return db.query("SELECT id,kind,to_addr,subject,status,error,call_id,created_at,sent_at FROM outbox ORDER BY id DESC LIMIT ?", (limit,))


# ---- 1) Resumen al colgar (al dueño) + 2) datos del llamante ----
def call_summary_mail(call_id: str) -> Optional[int]:
    ensure()
    c = db.one("SELECT * FROM calls WHERE id=?", (call_id,))
    if not c or not (c.get("summary") or "").strip() or c["summary"].startswith("Llamada sin conversación"):
        return None
    if db.one("SELECT id FROM outbox WHERE kind='call_summary' AND call_id=?", (call_id,)):
        return None
    ct = db.one("SELECT * FROM contacts WHERE phone=?", (c.get("caller_number"),)) or {}
    lead = db.one("SELECT * FROM leads WHERE call_id=?", (call_id,)) or {}
    who = ct.get("name") or c.get("caller_name") or c.get("caller_number") or "Llamante desconocido"
    body = (f"Llamada atendida por Maya\n\nDe: {who}\nTeléfono: {c.get('caller_number') or 'no disponible'}\n"
            f"Email: {ct.get('email') or 'no indicado'}\nResumen: {c['summary']}\n"
            + (f"Servicio de interés: {lead.get('service')}\nPetición: {lead.get('request')}\nSiguiente paso: {lead.get('next_step')}\n" if lead else "")
            + ("\n⚠ Oportunidad caliente: conviene devolver la llamada hoy.\n" if lead.get("hot") else "")
            + f"\nReferencia de llamada: {call_id}\n")
    return queue("call_summary", OWNER(), f"[Maya] Llamada de {who}", body, call_id)


# ---- 4) Correo a cliente: siempre borrador con aprobación del dueño ----
def draft_client_mail(to: str, subject: str, body: str, call_id: Optional[str] = None) -> int:
    return queue("client_draft", to, subject, body, call_id, needs_approval=True)


# ---- 5) Citas con disponibilidad ----
def _ics(a: Dict[str, Any]) -> str:
    s = datetime.utcfromtimestamp(a["start_ts"]); e = s + timedelta(minutes=a["minutes"])
    f = "%Y%m%dT%H%M%SZ"
    return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Island Crew//Maya//ES\r\nMETHOD:REQUEST\r\nBEGIN:VEVENT\r\n"
            f"UID:{uuid.uuid4()}@islandcrew.es\r\nDTSTAMP:{datetime.utcnow().strftime(f)}\r\nDTSTART:{s.strftime(f)}\r\nDTEND:{e.strftime(f)}\r\n"
            f"SUMMARY:Reunión Island Crew - {a.get('name') or 'cliente'}\r\nDESCRIPTION:{(a.get('topic') or '')[:200]}\r\n"
            f"ORGANIZER:mailto:{FROM()}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")


def is_free(start_ts: float, minutes: int = 30) -> bool:
    ensure()
    end = start_ts + minutes * 60
    return not db.query("SELECT id FROM appointments WHERE status='CONFIRMED' AND start_ts < ? AND start_ts + minutes*60 > ?", (end, start_ts))


def free_slots(days: int = 5, minutes: int = 30, start_h: int = 10, end_h: int = 18, limit: int = 6) -> List[float]:
    out: List[float] = []
    d = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    for _ in range(days * 24):
        if d.weekday() < 5 and start_h <= d.hour < end_h and is_free(d.timestamp(), minutes):
            out.append(d.timestamp())
            if len(out) >= limit:
                break
        d += timedelta(hours=1)
    return out


def book(start_ts: float, name: str, phone: str = "", email: str = "", topic: str = "", call_id: Optional[str] = None,
         minutes: int = 30) -> Dict[str, Any]:
    ensure()
    if not is_free(start_ts, minutes):
        return {"ok": False, "error": "Ese hueco ya está ocupado", "alternativas": free_slots(limit=3)}
    cur = db.execute("INSERT INTO appointments(call_id,name,phone,email,topic,start_ts,minutes,created_at) VALUES(?,?,?,?,?,?,?,?)",
                     (call_id, name, phone, email, topic, start_ts, minutes, time.time()))
    a = db.one("SELECT * FROM appointments WHERE id=?", (cur.lastrowid,))
    when = datetime.fromtimestamp(start_ts).strftime("%d/%m/%Y %H:%M")
    ics = _ics(a)
    queue("appointment_owner", OWNER(), f"[Maya] Cita: {name} · {when}", f"Cita confirmada\n{name} · {phone} · {email}\n{when} ({minutes} min)\nTema: {topic}\n", call_id, ics)
    if email:  # la confirmación al cliente solo tiene datos ya confirmados por él; sin precios ni promesas
        queue("appointment_client", email, f"Confirmación de tu reunión con Island Crew · {when}",
              f"Hola {name},\n\nTe confirmamos tu reunión con Island Crew el {when} ({minutes} min).\n\nUn saludo,\nIsland Crew · hola@islandcrew.es\n", call_id, ics)
    return {"ok": True, "id": a["id"], "when": when}


# ---- 7) Seguimiento diario ----
def daily_followup() -> Optional[int]:
    ensure()
    cbs = db.query("SELECT caller_name,caller_number,reason FROM callbacks WHERE status IN ('REQUESTED','ASSIGNED') ORDER BY priority,created_at LIMIT 20")
    hot = db.query("SELECT l.service,l.next_step,c.name,c.phone FROM leads l LEFT JOIN contacts c ON c.id=l.contact_id "
                   "WHERE l.hot=1 ORDER BY l.ts DESC LIMIT 10")
    pend = db.query("SELECT id,to_addr,subject FROM outbox WHERE status='PENDING_APPROVAL'")
    if not (cbs or hot or pend):
        return None
    lines = ["Seguimiento diario de Maya\n"]
    if cbs:
        lines += ["Devoluciones de llamada pendientes:"] + [f"- {x['caller_name'] or '?'} ({x['caller_number'] or '?'}): {x['reason']}" for x in cbs]
    if hot:
        lines += ["\nOportunidades calientes:"] + [f"- {x['name'] or '?'} ({x['phone'] or '?'}): {x['service']} → {x['next_step']}" for x in hot]
    if pend:
        lines += ["\nCorreos a clientes esperando tu aprobación (Oficina → Correo):"] + [f"- #{x['id']} a {x['to_addr']}: {x['subject']}" for x in pend]
    return queue("daily_followup", OWNER(), "[Maya] Pendientes de hoy", "\n".join(lines))


# ---- Citas pedidas durante la llamada: se extraen al colgar y solo se reservan si el hueco está libre ----
async def appointment_from_call(call_id: str) -> Optional[Dict[str, Any]]:
    from . import llm
    ensure()
    c = db.one("SELECT * FROM calls WHERE id=?", (call_id,))
    if not c or db.one("SELECT id FROM appointments WHERE call_id=?", (call_id,)):
        return None
    import json as _j
    lines = [x for x in (_j.loads(c["transcript"]) if isinstance(c.get("transcript"), str) else (c.get("transcript") or [])) if x.get("who") == "caller"]
    if not lines:
        return None
    now = datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
    conv = "\n".join(x["text"] for x in lines[-20:])
    try:
        out = await llm.chat_json([{"role": "user", "content": (
            f"Ahora es {now}. Del cliente en esta llamada, ¿pidió o aceptó una reunión/cita con fecha y hora CONCRETAS? "
            'Responde SOLO JSON {"when": "YYYY-MM-DD HH:MM" o null, "name": string|null, "email": string|null, "topic": string|null}. '
            "No inventes: si no hay fecha y hora dichas por el cliente, when=null.\n\n" + conv)}], temperature=0.0, timeout=60, yield_to_calls_=True)
        when = out.get("when")
        if not when:
            return None
        ts = datetime.strptime(str(when)[:16], "%Y-%m-%d %H:%M").timestamp()
    except Exception:  # noqa: BLE001
        return None
    if ts < time.time():
        return None
    name = str(out.get("name") or c.get("caller_name") or "cliente")[:80]
    res = book(ts, name, c.get("caller_number") or "", str(out.get("email") or ""), str(out.get("topic") or ""), call_id)
    if not res.get("ok"):
        queue("appointment_conflict", OWNER(), f"[Maya] {name} pidió una cita en un hueco ocupado",
              f"{name} ({c.get('caller_number')}) pidió {when}, pero ya está ocupado. Propón otro hueco.", call_id)
    return res


async def loop() -> None:
    """Cada 10 min reintenta correos pendientes; a las 09:00 envía el seguimiento diario (una vez al día)."""
    import asyncio
    last_day = ""
    while True:
        try:
            await asyncio.sleep(600)
            retry_pending()
            n = datetime.now()
            if n.hour >= 9 and last_day != n.strftime("%Y-%m-%d"):
                last_day = n.strftime("%Y-%m-%d")
                if not db.one("SELECT id FROM outbox WHERE kind='daily_followup' AND created_at>?", (time.time() - 20 * 3600,)):
                    daily_followup()
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            events.emit("mail.error", details={"error": str(e)[:200]}, outcome="warning")
