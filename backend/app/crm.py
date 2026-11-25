"""CRM de la centralita: reconoce al llamante por su número, guarda contactos y pedidos, escribe la bitácora diaria
y mantiene al día un Excel (Island_Crew_Llamadas.xlsx) tras cada llamada."""
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import config, db, events, llm

EXCEL_PATH = config.DATA_DIR / "exports" / "Island_Crew_Llamadas.xlsx"
_lock = threading.Lock()

# ---------- Catálogo de servicios (borrador editable en Ajustes; solo lo confirmado lleva precio) ----------
DEFAULT_CATALOG = [
    {"code": "WEB", "name": "Página web base", "price": "desde 249 €", "pitch": "web profesional lista para captar clientes"},
    {"code": "AI_OFFICE", "name": "Island Crew AI Office (oficina IA con centralita)", "price": "299 € – 2.499 € según alcance",
     "pitch": "equipo de agentes IA que atiende llamadas, organiza consultas y hace seguimiento"},
    {"code": "CARTA_VIVA", "name": "Carta Viva (menú digital con QR)", "price": "49 € – 199 €", "pitch": "carta digital con QR para restaurantes y bares"},
    {"code": "REDES", "name": "Cabra Social (redes y contenido)", "price": "99 € – 399 €", "pitch": "calendario y organización de publicaciones y campañas"},
    {"code": "ADS", "name": "Island Crew Ads (publicidad)", "price": "149 € – 499 €", "pitch": "planificación y gestión de campañas con seguimiento de leads"},
    {"code": "MUSICA", "name": "Cabra Beat (jingles y música de marca)", "price": "49 € – 299 €", "pitch": "jingles, intros y audio para publicidad y redes"},
    {"code": "CRM", "name": "Island Crew CRM & Leads", "price": "149 € – 599 €", "pitch": "contactos, oportunidades y seguimiento comercial"},
    {"code": "AUTOMATIZACION", "name": "Island Crew Automation", "price": "199 € – 999 €", "pitch": "automatiza tareas repetitivas y avisos"},
    {"code": "RECLUTAMIENTO", "name": "Reclutamiento Island Crew (personal para negocios)", "price": "90 € por trabajador posicionado",
     "pitch": "conecta tu negocio con candidatos; condiciones de cobro y garantías pendientes de aprobar"},
    {"code": "SUITE", "name": "Island Crew Suite (software)", "price": "", "pitch": "fábricas de música, publicaciones y Carta Viva en tu ordenador"},
    {"code": "OTRO", "name": "Otro / a medida", "price": "", "pitch": "proyecto a medida"},
]
PACKS = "Packs de AI Office: Crew Starter 299 € (1 agente, 1 departamento), Crew Business 799 € (hasta 5 agentes y departamentos, CRM básico), " \
        "Crew Pro 1.499 € (hasta 14 agentes, orquestador, atención telefónica IA), Crew Enterprise desde 2.499 € (a medida)."


def catalog() -> List[Dict[str, str]]:
    return db.jload(db.get_setting("catalog_json"), None) or DEFAULT_CATALOG


def sales_playbook() -> str:
    """Bloque corto (va en el prompt de TODOS los agentes): qué vendemos y cómo se vende con ética."""
    from . import brand
    cat = catalog()
    if not brand.is_default() and {(x["code"], x["name"], x.get("price", "")) for x in cat} <= {(d["code"], d["name"], d.get("price", "")) for d in DEFAULT_CATALOG}:
        # Marca de otra empresa con el catálogo de plantilla de Island Crew: NO se ofrecen sus servicios ni precios
        return ("No hay catálogo ni precios configurados para esta empresa: no inventes servicios, precios, packs ni garantías. "
                "Recoge lo que necesita la persona y ofrece que el equipo le devuelva la llamada.")
    items = "; ".join(f"{s['name']}" + (f" ({s['price']})" if s.get("price") else " (a propuesta)") for s in cat)
    return ("Island Crew vende: " + items + ". " + PACKS + " Precios sin IVA e iniciales; los costes externos (llamadas, números, IA, WhatsApp) se pagan aparte y con transparencia. "
            "Venta consultiva y ética: entiende primero el negocio con UNA pregunta cada vez, recomienda UN servicio principal (y como mucho un complemento) explicando el beneficio, "
            "da solo los precios de esta lista, no inventes resultados, garantías ni casos de éxito, y propón un siguiente paso (propuesta, demostración o pasar con una persona). "
            "Pide, de uno en uno y sin interrogar, nombre, negocio y WhatsApp. Sin presión, sin falsa urgencia ni descuentos inventados: si dice «hoy no», despídete bien. "
            "Si pide una persona o está enfadado, ofrece pasarlo. Soporte urgente va antes que vender.")


# ---------- Tablas ----------
def _init() -> None:
    db.execute("CREATE TABLE IF NOT EXISTS contacts (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT UNIQUE, name TEXT, business TEXT, "
               "whatsapp TEXT, email TEXT, first_call REAL, last_call REAL, calls INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'NUEVO', "
               "interest TEXT, notes TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS leads (id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT UNIQUE, contact_id INTEGER, ts REAL, "
               "service TEXT, request TEXT, budget TEXT, next_step TEXT, hot INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'PENDIENTE', "
               "summary TEXT)")


def norm_phone(p: Optional[str]) -> str:
    d = re.sub(r"[^\d+]", "", p or "")
    if d.startswith("00"):
        d = "+" + d[2:]
    if d and not d.startswith("+") and len(d) == 9:  # móvil/fijo español sin prefijo
        d = "+34" + d
    return d


def lookup(number: Optional[str]) -> Optional[Dict[str, Any]]:
    _init()
    n = norm_phone(number)
    return db.one("SELECT * FROM contacts WHERE phone=?", (n,)) if n else None


def caller_context(number: Optional[str]) -> str:
    """Texto para el agente cuando el número ya es conocido (lo saluda por su nombre y no repite preguntas)."""
    c = lookup(number)
    if not c or not (c["calls"] or 0):
        return ""
    bits = [f"Cliente conocido (ha llamado {c['calls']} veces)"]
    for k, lab in (("name", "nombre"), ("business", "negocio"), ("interest", "interés"), ("notes", "notas")):
        if c.get(k):
            bits.append(f"{lab}: {c[k]}")
    return ". ".join(bits) + ". No le vuelvas a pedir esos datos; salúdalo por su nombre."


# ---------- Registro tras la llamada ----------
async def record_call(call_id: str) -> None:
    """Extrae nombre, negocio, WhatsApp, servicio y siguiente paso de la conversación y los guarda; actualiza el Excel."""
    from . import phone
    _init()
    c = phone._call(call_id)
    lines = [x for x in c["transcript"] if x["who"] != "system"]
    callers = [x["text"] for x in lines if x["who"] == "caller"]
    number = norm_phone(c.get("caller_number"))
    if not callers:
        return
    conv = "\n".join(f"{'Cliente' if x['who'] == 'caller' else 'IA'}: {x['text']}" for x in lines[-30:])
    codes = ", ".join(s["code"] for s in catalog())
    data: Dict[str, Any] = {}
    try:
        data = await llm.chat_json([{"role": "user", "content": (
            "De esta llamada extrae SOLO lo que el cliente dijo de verdad (si no lo dijo, null). Responde SOLO JSON: "
            '{"name": string|null, "business": string|null, "whatsapp": string|null, "email": string|null, '
            f'"service": uno de [{codes}] o null, "request": "qué pide, 1 frase", "budget": string|null, '
            '"next_step": "qué queda por hacer", "hot": true si quiere contratar ya, "interest": "resumen de interés en pocas palabras"}\n\n' + conv)}],
            temperature=0.1, timeout=90, yield_to_calls_=True)
    except Exception:  # noqa: BLE001
        data = {}
    if not data.get("whatsapp") and re.search(r"\b\d{9}\b", " ".join(callers).replace(" ", "")):
        m = re.search(r"\d{9}", " ".join(callers).replace(" ", ""))
        data["whatsapp"] = m.group(0) if m else None
    key = number or f"app:{c.get('caller') or 'desconocido'}"
    now = time.time()
    with _lock:
        row = db.one("SELECT * FROM contacts WHERE phone=?", (key,))
        vals = {k: (str(data[k]).strip()[:200] if data.get(k) else None) for k in ("name", "business", "whatsapp", "email", "interest")}
        if row:
            db.execute("UPDATE contacts SET name=COALESCE(?,name), business=COALESCE(?,business), whatsapp=COALESCE(?,whatsapp), "
                       "email=COALESCE(?,email), interest=COALESCE(?,interest), last_call=?, calls=calls+1 WHERE id=?",
                       (vals["name"], vals["business"], vals["whatsapp"], vals["email"], vals["interest"], now, row["id"]))
            cid = row["id"]
        else:
            cur = db.execute("INSERT INTO contacts(phone,name,business,whatsapp,email,first_call,last_call,calls,interest) VALUES(?,?,?,?,?,?,?,1,?)",
                             (key, vals["name"] or c.get("caller_name"), vals["business"], vals["whatsapp"] or (number or None), vals["email"], now, now, vals["interest"]))
            cid = cur.lastrowid
        if data.get("hot"):
            db.execute("UPDATE contacts SET status='CALIENTE' WHERE id=?", (cid,))
        db.execute("INSERT OR REPLACE INTO leads(call_id,contact_id,ts,service,request,budget,next_step,hot,summary) VALUES(?,?,?,?,?,?,?,?,?)",
                   (call_id, cid, c["started_at"], str(data.get("service") or "")[:40], str(data.get("request") or "")[:300],
                    str(data.get("budget") or "")[:80], str(data.get("next_step") or "")[:300], 1 if data.get("hot") else 0, c.get("summary") or ""))
    events.emit("crm.updated", details={"call": call_id, "contact": cid})
    try:
        export_excel()
    except Exception as e:  # noqa: BLE001
        events.emit("crm.excel_error", details={"error": str(e)[:200]}, outcome="warning")


# ---------- Consultas ----------
def _fmt(ts: Optional[float]) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else ""


def contacts() -> List[Dict[str, Any]]:
    _init()
    return db.query("SELECT * FROM contacts ORDER BY last_call DESC LIMIT 1000")


def bitacora(day: str = "") -> List[Dict[str, Any]]:
    """Todo lo que pasó en la centralita, llamada a llamada, más reciente primero (por día si se indica AAAA-MM-DD)."""
    _init()
    sql = ("SELECT c.id, c.started_at, c.ended_at, c.caller_number, c.caller_name, c.extension, c.agent_id, c.direction, c.outcome, c.summary, "
           "c.language, c.urgency, l.service, l.request, l.next_step, l.hot, k.name AS cname, k.business, k.whatsapp, k.calls "
           "FROM calls c LEFT JOIN leads l ON l.call_id=c.id LEFT JOIN contacts k ON k.id=l.contact_id")
    p: List[Any] = []
    if day:
        t0 = datetime.strptime(day, "%Y-%m-%d").timestamp()
        sql += " WHERE c.started_at>=? AND c.started_at<?"
        p += [t0, t0 + 86400]
    rows = db.query(sql + " ORDER BY c.started_at DESC LIMIT 500", p)
    for r in rows:
        r["when"] = _fmt(r["started_at"])
        r["dur_s"] = round((r["ended_at"] or r["started_at"]) - r["started_at"])
    return rows


# ---------- Excel ----------
def export_excel() -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    _init()
    wb = Workbook()
    head_fill, head_font = PatternFill("solid", fgColor="0B2A4A"), Font(bold=True, color="FFFFFF")

    def sheet(ws, title, headers, rows, widths):
        ws.title = title
        ws.append(headers)
        for cell in ws[1]:
            cell.fill, cell.font = head_fill, head_font
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    cts = contacts()
    sheet(wb.active, "Llamantes", ["Teléfono", "Nombre", "Negocio", "WhatsApp", "Email", "Llamadas", "Primera llamada", "Última llamada", "Estado", "Interés"],
          [[k["phone"], k["name"], k["business"], k["whatsapp"], k["email"], k["calls"], _fmt(k["first_call"]), _fmt(k["last_call"]), k["status"], k["interest"]] for k in cts],
          [16, 22, 22, 16, 26, 9, 17, 17, 12, 40])
    leads = db.query("SELECT l.*, k.name, k.phone, k.business, k.whatsapp FROM leads l LEFT JOIN contacts k ON k.id=l.contact_id ORDER BY l.ts DESC")
    sheet(wb.create_sheet(), "Pedidos", ["Fecha", "Llamada", "Nombre", "Teléfono", "WhatsApp", "Negocio", "Servicio", "Qué pide", "Presupuesto", "Siguiente paso", "Caliente", "Estado"],
          [[_fmt(l["ts"]), l["call_id"], l["name"], l["phone"], l["whatsapp"], l["business"], l["service"], l["request"], l["budget"], l["next_step"],
            "SÍ" if l["hot"] else "", l["status"]] for l in leads], [17, 11, 20, 16, 16, 20, 14, 40, 14, 36, 9, 12])
    bit = bitacora()
    sheet(wb.create_sheet(), "Bitácora", ["Fecha y hora", "Llamada", "Número", "Cliente", "Extensión", "Duración (s)", "Resultado", "Resumen"],
          [[b["when"], b["id"], b["caller_number"], b["cname"] or b["caller_name"], b["extension"], b["dur_s"], b["outcome"], b["summary"]] for b in bit],
          [17, 11, 16, 20, 10, 11, 12, 70])
    EXCEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = EXCEL_PATH.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    tmp.replace(EXCEL_PATH)
    return EXCEL_PATH
