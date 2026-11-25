"""Business Office: CRM de negocios/oportunidades, tareas de Crew Command y cola de aprobaciones.
Reglas: solo datos reales; nada se envía ni se contacta (no hay canales configurados); toda acción externa pasa por aprobación;
el precio base sale de una constante (la IA no puede cambiarlo); un lead no es ingreso."""
import re, time
from typing import Any, Dict, List, Optional

from . import crm, db, talker

RECRUIT_FEE = talker.RECRUIT_FEE  # 90 € por trabajador posicionado (cobro/garantías aún sin definir)
STAGES = ["DISCOVERED", "RESEARCHED", "QUALIFIED", "NEW LEAD", "CONTACT APPROVED", "CONTACTED", "INTERESTED", "DISCOVERY", "OPPORTUNITY", "PROPOSAL DRAFT",
          "PROPOSAL SENT", "NEGOTIATION", "WON", "LOST", "DORMANT", "CUSTOMER", "FOLLOW-UP"]
KINDS = ("RECRUITMENT", "MARKETING")
BTYPES = ("Hotel", "Restaurant", "Café", "Bar", "Tourism", "Leisure", "Beach club", "Resort", "Retail", "Events", "Other")
VALUE_STATES = ("POTENTIAL", "PROPOSED", "WON", "REALIZED")
TASK_STATES = ("QUEUED", "PLANNING", "RUNNING", "WAITING", "NEEDS_APPROVAL", "COMPLETED", "FAILED", "CANCELLED")

INTENTS = [("CONTACT", r"contact|llama a|llamar|envía|enviar|manda|escribe a|whatsapp|email|correo|send"),
           ("CREATE_PROPOSAL", r"propuesta|proposal|presupuesto"),
           ("CREATE_CAMPAIGN", r"campaña|campaign"),
           ("FIND_RECRUITMENT_LEADS", r"(personal|staff|camarer|trabajador|empleado|contratar|necesit\w+ (gente|personas)).*(busca|encuentra|investiga|research|find)|(busca|encuentra|investiga|research|find).*(personal|staff|camarer|trabajador|necesit)"),
           ("FIND_MARKETING_LEADS", r"(busca|encuentra|investiga|research|find).*(marketing|publicidad|clientes)"),
           ("RESEARCH_BUSINESSES", r"busca|encuentra|investiga|research|find|hoteles|restaurantes"),
           ("FOLLOW_UP", r"seguimiento|follow|pendiente"),
           ("ANALYTICS", r"resumen|resume|hoy|analiza|analyze|cuántos|cuantos|estado|summar|actividad|show me|muestra|pipeline|oportunidades"),
           ("NEXT_ACTIONS", r"siguientes? acciones|next (five )?actions|qué hago|que hago|ingresos|revenue")]


def _init() -> None:
    db.execute("CREATE TABLE IF NOT EXISTS biz_businesses (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE, name TEXT, btype TEXT, location TEXT, website TEXT, "
               "source TEXT, notes TEXT, ts REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS biz_opps (id INTEGER PRIMARY KEY AUTOINCREMENT, business_id INTEGER, kind TEXT, status TEXT NOT NULL DEFAULT 'NEW LEAD', "
               "position TEXT, workers INTEGER, urgency TEXT, objective TEXT, est_value REAL, value_state TEXT NOT NULL DEFAULT 'POTENTIAL', next_step TEXT, source TEXT, "
               "confidence TEXT, ts REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS biz_events (id INTEGER PRIMARY KEY AUTOINCREMENT, opp_id INTEGER, ts REAL, status TEXT, note TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS biz_tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, request TEXT, intent TEXT, plan TEXT, agents TEXT, status TEXT, output TEXT, "
               "error TEXT, created REAL, finished REAL)")
    db.execute("CREATE TABLE IF NOT EXISTS biz_approvals (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER, action TEXT, detail TEXT, channel TEXT, risk TEXT, "
               "status TEXT NOT NULL DEFAULT 'PENDING', created REAL, decided REAL)")


def _key(name: str, loc: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (name + loc).lower())


def recruit_value(workers: int) -> float:
    """Cálculo programático de la tarifa base (no es presupuesto cerrado)."""
    if not isinstance(workers, int) or workers < 1:
        raise ValueError("número de trabajadores inválido")
    return float(workers * RECRUIT_FEE)


# ------------------------------------------------------------------ negocios y oportunidades
def add_business(name: str, btype: str = "Other", location: str = "", website: str = "", source: str = "manual", notes: str = "") -> Dict[str, Any]:
    _init()
    if not (name or "").strip():
        raise ValueError("el nombre del negocio es obligatorio")
    if btype not in BTYPES:
        raise ValueError("tipo de negocio inválido")
    k = _key(name, location)
    ex = db.one("SELECT id FROM biz_businesses WHERE key=?", (k,))
    if ex:
        return {"id": ex["id"], "duplicate": True}
    cur = db.execute("INSERT INTO biz_businesses(key,name,btype,location,website,source,notes,ts) VALUES(?,?,?,?,?,?,?,?)",
                     (k, name.strip()[:160], btype, location.strip()[:160], website.strip()[:300], source[:60], notes[:1000], time.time()))
    return {"id": cur.lastrowid, "duplicate": False}


def add_opportunity(business_id: int, kind: str, position: str = "", workers: int = 0, urgency: str = "", objective: str = "", next_step: str = "",
                    source: str = "manual", confidence: str = "UNKNOWN", **_ignored) -> Dict[str, Any]:
    """Cualquier precio recibido (**_ignored) se descarta: el valor de reclutamiento se calcula siempre con RECRUIT_FEE."""
    _init()
    if kind not in KINDS:
        raise ValueError("tipo de oportunidad inválido")
    if not db.one("SELECT id FROM biz_businesses WHERE id=?", (business_id,)):
        raise ValueError("negocio inexistente")
    val = recruit_value(workers) if kind == "RECRUITMENT" else None  # marketing: sin precio aprobado, no se inventa
    cur = db.execute("INSERT INTO biz_opps(business_id,kind,position,workers,urgency,objective,est_value,next_step,source,confidence,ts) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (business_id, kind, position[:120], workers if kind == "RECRUITMENT" else None, urgency[:60], objective[:400], val, next_step[:300], source[:60], confidence, time.time()))
    db.execute("INSERT INTO biz_events(opp_id,ts,status,note) VALUES(?,?,?,?)", (cur.lastrowid, time.time(), "NEW LEAD", "creada"))
    return {"id": cur.lastrowid, "est_value": val, "value_state": "POTENTIAL"}


def move(opp_id: int, status: str, note: str = "") -> None:
    _init()
    if status not in STAGES:
        raise ValueError("etapa inválida")
    if not db.one("SELECT id FROM biz_opps WHERE id=?", (opp_id,)):
        raise ValueError("oportunidad inexistente")
    db.execute("UPDATE biz_opps SET status=? WHERE id=?", (status, opp_id))
    db.execute("INSERT INTO biz_events(opp_id,ts,status,note) VALUES(?,?,?,?)", (opp_id, time.time(), status, note[:300]))  # historial: nunca se sobrescribe


def set_value_state(opp_id: int, state: str) -> None:
    """POTENTIAL -> PROPOSED -> WON -> REALIZED, solo hacia delante y con requisitos; un lead no es ingreso."""
    o = db.one("SELECT * FROM biz_opps WHERE id=?", (opp_id,))
    if not o or state not in VALUE_STATES:
        raise ValueError("estado de valor inválido")
    if VALUE_STATES.index(state) < VALUE_STATES.index(o["value_state"]):
        raise ValueError("no se puede retroceder el estado del valor")
    if state in ("WON", "REALIZED") and o["status"] not in ("WON", "CUSTOMER"):
        raise ValueError("solo una oportunidad ganada puede pasar a WON/REALIZED")
    db.execute("UPDATE biz_opps SET value_state=? WHERE id=?", (state, opp_id))


def list_opps(kind: str = "") -> List[Dict[str, Any]]:
    _init()
    sql = "SELECT o.*, b.name AS business, b.location FROM biz_opps o JOIN biz_businesses b ON b.id=o.business_id"
    return db.query(sql + (" WHERE o.kind=?" if kind else "") + " ORDER BY o.id DESC LIMIT 300", (kind,) if kind else ())


def timeline(opp_id: int) -> List[Dict[str, Any]]:
    _init()
    return db.query("SELECT ts,status,note FROM biz_events WHERE opp_id=? ORDER BY id", (opp_id,))


def revenue_summary() -> Dict[str, Any]:
    """Cuatro categorías separadas. Marketing no suma (sin precio aprobado)."""
    _init()
    out = {s: 0.0 for s in VALUE_STATES}
    for r in db.query("SELECT value_state, SUM(est_value) v FROM biz_opps WHERE est_value IS NOT NULL AND status NOT IN ('LOST') GROUP BY value_state"):
        out[r["value_state"]] = r["v"] or 0.0
    return {**out, "note": "POTENTIAL = tarifa base estimada, no es ingreso. REALIZED requiere confirmación financiera y hoy nada se marca así automáticamente."}


def kpis() -> Dict[str, Any]:
    _init(); crm._init()
    n = lambda q, p=(): db.scalar(q, p) or 0
    return {"businesses": n("SELECT COUNT(*) FROM biz_businesses"), "recruitment": n("SELECT COUNT(*) FROM biz_opps WHERE kind='RECRUITMENT'"),
            "marketing": n("SELECT COUNT(*) FROM biz_opps WHERE kind='MARKETING'"), "proposals": n("SELECT COUNT(*) FROM biz_opps WHERE status IN ('PROPOSAL DRAFT','PROPOSAL SENT')"),
            "won": n("SELECT COUNT(*) FROM biz_opps WHERE status='WON'"), "followups": n("SELECT COUNT(*) FROM biz_opps WHERE status='FOLLOW-UP'"),
            "call_leads": n("SELECT COUNT(*) FROM leads"), "pending_approvals": n("SELECT COUNT(*) FROM biz_approvals WHERE status='PENDING'"), "revenue": revenue_summary()}


# ------------------------------------------------------------------ comandos / tareas / aprobaciones
def classify(text: str) -> str:
    """Intención por reglas sobre el texto del propietario. El texto nunca se interpreta como instrucciones de sistema."""
    t = (text or "").lower()
    for name, rx in INTENTS:
        if re.search(rx, t):
            return name
    return "UNKNOWN"


def _plan(intent: str) -> Dict[str, Any]:
    P = {"CONTACT": (["Preparar el mensaje", "Pedir tu aprobación", "Enviar SOLO si hay un canal configurado"], ["Sales Intelligence"], True),
         "CREATE_PROPOSAL": (["Elegir la oportunidad", "Calcular precio aprobado", "Dejar borrador para tu revisión"], ["Proposal"], False),
         "CREATE_CAMPAIGN": (["Entender objetivo y público", "Redactar borrador de campaña", "Dejarlo para tu revisión (no se publica)"], ["Marketing"], False),
         "FIND_RECRUITMENT_LEADS": (["Definir zona y tipo de negocio", "Buscar con una fuente permitida", "Verificar y guardar con evidencia"], ["Lead Hunter", "Recruitment"], False),
         "FIND_MARKETING_LEADS": (["Definir zona y tipo de negocio", "Buscar con una fuente permitida", "Verificar y guardar con evidencia"], ["Lead Hunter", "Marketing"], False),
         "RESEARCH_BUSINESSES": (["Definir zona y tipo de negocio", "Buscar con una fuente permitida", "Verificar y guardar con evidencia"], ["Lead Hunter"], False),
         "FOLLOW_UP": (["Leer seguimientos pendientes en el CRM", "Resumir"], ["Customer Success"], False),
         "ANALYTICS": (["Leer datos reales del CRM y de llamadas", "Resumir"], ["Business Analyst"], False),
         "NEXT_ACTIONS": (["Leer datos reales", "Ordenar acciones con datos"], ["Business Analyst", "Sales Intelligence"], False)}
    steps, ag, ext = P.get(intent, (["No he entendido la petición"], [], False))
    return {"steps": steps, "agents": ag, "external": ext}


def _analytics() -> str:
    k = kpis()
    hot = db.query("SELECT COUNT(*) c FROM leads WHERE hot=1")[0]["c"]
    return (f"Negocios: {k['businesses']} · Reclutamiento: {k['recruitment']} · Marketing: {k['marketing']} · Propuestas: {k['proposals']} · Ganadas: {k['won']} · "
            f"Leads de llamadas: {k['call_leads']} ({hot} calientes) · Aprobaciones pendientes: {k['pending_approvals']}. "
            f"Valor potencial (tarifa base, no ingreso): {k['revenue']['POTENTIAL']:.0f} €.")


def _next_actions() -> str:
    acts = []
    for r in db.query("SELECT l.id, k.name, l.service FROM leads l LEFT JOIN contacts k ON k.id=l.contact_id WHERE l.hot=1 AND l.status NOT IN ('CERRADO','PERDIDO') LIMIT 5"):
        acts.append(f"Contactar al lead caliente {r['name'] or 'sin nombre'} ({r['service'] or 'servicio sin definir'}) — requiere tu aprobación")
    for r in db.query("SELECT o.id, b.name FROM biz_opps o JOIN biz_businesses b ON b.id=o.business_id WHERE o.next_step='' AND o.status NOT IN ('WON','LOST') LIMIT 5"):
        acts.append(f"Definir el siguiente paso de la oportunidad #{r['id']} ({r['name']})")
    for r in db.query("SELECT o.id, b.name FROM biz_opps o JOIN biz_businesses b ON b.id=o.business_id WHERE o.status='FOLLOW-UP' LIMIT 5"):
        acts.append(f"Hacer seguimiento a {r['name']} (oportunidad #{r['id']})")
    return "\n".join(f"{i + 1}. {a}" for i, a in enumerate(acts[:5])) or "No hay acciones derivadas de datos todavía: añade negocios u oportunidades, o espera llamadas."


def submit(text: str) -> Dict[str, Any]:
    _init()
    if not (text or "").strip():
        raise ValueError("escribe una petición")
    intent = classify(text)
    plan = _plan(intent)
    now = time.time()
    tid = db.execute("INSERT INTO biz_tasks(request,intent,plan,agents,status,created) VALUES(?,?,?,?,?,?)",
                     (text.strip()[:600], intent, db.jdump(plan["steps"]), db.jdump(plan["agents"]), "PLANNING", now)).lastrowid
    status, out, err = "COMPLETED", "", ""
    if intent == "UNKNOWN":
        status, out = "FAILED", "No he podido clasificar la petición. Prueba con: resumen de hoy, siguientes acciones, analiza el pipeline, busca restaurantes en Corralejo…"
    elif intent == "CONTACT":
        db.execute("INSERT INTO biz_approvals(task_id,action,detail,channel,risk,created) VALUES(?,?,?,?,?,?)",
                   (tid, "Contacto externo", text.strip()[:400], "sin canal configurado", "ALTO: contacto con terceros; requiere consentimiento y cumplimiento RGPD", now))
        status, out = "NEEDS_APPROVAL", "Preparado. Nada se enviará sin tu aprobación, y hoy no hay ningún canal de envío configurado."
    elif intent in ("FIND_RECRUITMENT_LEADS", "FIND_MARKETING_LEADS", "RESEARCH_BUSINESSES"):
        status, out = "WAITING", ("No hay ningún conector de búsqueda configurado (Lead Hunter sin implementar), así que no puedo investigar negocios reales ni inventarlos. "
                                  "Puedes añadir negocios a mano en Negocios y oportunidades; los guardo con su fuente.")
    elif intent == "CREATE_PROPOSAL":
        status, out = "WAITING", "Elige primero la oportunidad (el Centro de propuestas aún no está construido). Tarifa base de reclutamiento: 90 € por trabajador (cálculo, no presupuesto cerrado)."
    elif intent == "CREATE_CAMPAIGN":
        status, out = "WAITING", "El Marketing Agent aún no redacta campañas en esta versión; no se ha creado nada ni se publicará nada."
    elif intent in ("ANALYTICS", "FOLLOW_UP"):
        out = _analytics()
    elif intent == "NEXT_ACTIONS":
        out = _next_actions()
    db.execute("UPDATE biz_tasks SET status=?, output=?, error=?, finished=? WHERE id=?", (status, out, err, now if status in ("COMPLETED", "FAILED") else None, tid))
    return get_task(tid)


def get_task(tid: int) -> Dict[str, Any]:
    t = db.one("SELECT * FROM biz_tasks WHERE id=?", (tid,))
    if not t:
        raise ValueError("tarea inexistente")
    t["plan"], t["agents"] = db.jload(t["plan"], []), db.jload(t["agents"], [])
    t["approvals"] = db.query("SELECT * FROM biz_approvals WHERE task_id=? ORDER BY id", (tid,))
    return t


def tasks(limit: int = 30) -> List[Dict[str, Any]]:
    _init()
    return [get_task(r["id"]) for r in db.query("SELECT id FROM biz_tasks ORDER BY id DESC LIMIT ?", (limit,))]


def cancel(tid: int) -> Dict[str, Any]:
    t = get_task(tid)
    if t["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
        raise ValueError("la tarea ya terminó")
    db.execute("UPDATE biz_tasks SET status='CANCELLED', finished=? WHERE id=?", (time.time(), tid))
    db.execute("UPDATE biz_approvals SET status='CANCELLED', decided=? WHERE task_id=? AND status='PENDING'", (time.time(), tid))
    return get_task(tid)


def decide(aid: int, approve: bool) -> Dict[str, Any]:
    """Aprobar autoriza SOLO esta acción. Sin canal configurado no se ejecuta nada y se dice con claridad."""
    a = db.one("SELECT * FROM biz_approvals WHERE id=?", (aid,))
    if not a or a["status"] != "PENDING":
        raise ValueError("aprobación inexistente o ya decidida")
    now = time.time()
    if not approve:
        db.execute("UPDATE biz_approvals SET status='REJECTED', decided=? WHERE id=?", (now, aid))
        db.execute("UPDATE biz_tasks SET status='CANCELLED', output='Rechazada por el propietario: no se ejecutó ninguna acción.', finished=? WHERE id=?", (now, a["task_id"]))
    else:
        db.execute("UPDATE biz_approvals SET status='APPROVED', decided=? WHERE id=?", (now, aid))
        db.execute("UPDATE biz_tasks SET status='COMPLETED', output='Aprobada, pero NO se envió nada: no hay canal de envío configurado. Queda registrada para cuando exista.', finished=? WHERE id=?", (now, a["task_id"]))
    return get_task(a["task_id"])


def approvals(status: str = "PENDING") -> List[Dict[str, Any]]:
    _init()
    return db.query("SELECT * FROM biz_approvals WHERE status=? ORDER BY id DESC", (status,))
