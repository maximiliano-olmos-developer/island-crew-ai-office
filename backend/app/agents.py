"""Registro de agentes y departamentos, herramientas, permisos y construcción de prompts."""
import re
import time
import unicodedata
from typing import Any, Dict, List, Optional

from . import config, db, events, org_data

AGENT_STATES = ["IDLE", "THINKING", "WORKING", "COMMUNICATING", "CONSULTING", "ON_CALL", "TRANSFERRING", "REVIEWING", "WAITING",
                "ERROR", "OFFLINE"]

# Registro de herramientas. level: 0 lectura · 2 crear borradores/tareas · 4 externa (aprobación) · 5 prohibida
TOOLS: Dict[str, Dict[str, Any]] = {
    "buscar_conocimiento": {"level": 0, "desc": "Consultar documentos de la empresa autorizados para su departamento"},
    "redactar_entregable": {"level": 2, "desc": "Producir documentos, informes, borradores y planes"},
    "crear_tarea": {"level": 2, "desc": "Crear tareas internas"},
    "pedir_ayuda_departamento": {"level": 2, "desc": "Solicitar colaboración a otro departamento"},
    "guardar_memoria": {"level": 2, "desc": "Proponer un dato duradero para la memoria"},
    "transferir_llamada": {"level": 3, "desc": "Transferir una llamada entrante a otro agente o a una persona configurada"},
    "consultar_especialista": {"level": 2, "desc": "Consultar internamente a otro especialista durante una llamada"},
    "publicar_externo": {"level": 4, "desc": "Publicar en redes o webs (solo con aprobación humana)"},
    "enviar_email_real": {"level": 4, "desc": "Enviar emails reales (solo con aprobación humana)"},
    "contactar_cliente": {"level": 4, "desc": "Contactar a clientes en nombre del propietario (aprobación)"},
    "pagar": {"level": 5, "desc": "Realizar pagos o compras"},
    "firmar_contrato": {"level": 5, "desc": "Aceptar contratos"},
    "borrar_datos": {"level": 5, "desc": "Eliminar datos"},
    "acceder_credenciales": {"level": 5, "desc": "Acceder a contraseñas o secretos"},
    "cambiar_permisos": {"level": 5, "desc": "Cambiar permisos o seguridad"},
    "ejecutar_shell": {"level": 5, "desc": "Ejecutar comandos del sistema sin restricción"},
    "instalar_software": {"level": 5, "desc": "Instalar software"},
}
SENSITIVE = {k for k, v in TOOLS.items() if v["level"] >= 4}


def _now() -> float:
    return time.time()


def seed(force: bool = False) -> bool:
    """Crea el organigrama la primera vez. Devuelve True si sembró datos."""
    if not force and db.scalar("SELECT COUNT(*) FROM agents"):
        return False
    with db.transaction():
        c = db.connect()
        if force:
            c.execute("DELETE FROM agents")
            c.execute("DELETE FROM departments")
        for code, name, ext, desc, emoji in org_data.DEPARTMENTS:
            c.execute("INSERT OR REPLACE INTO departments(code,name,extension,description,emoji) VALUES(?,?,?,?,?)",
                      (code, name, ext, desc, emoji))
        managers = {a[0]: a[1] for a in org_data.AGENTS if a[5]}
        voices = {"RECEPTION": "Mónica", "SALES": "Paulina", "SUPPORT": "Jorge", "MARKETING": "Mónica"}
        for dep, aid, name, pos, role, is_mgr, autonomy in org_data.AGENTS:
            pers, style = org_data.PERSONALITY[dep]
            tools = list(org_data.DEFAULT_TOOLS)
            if dep == "RECEPTION":
                tools.append("transferir_llamada")
            if dep == "MARKETING":
                tools.append("publicar_externo")
            if dep == "SALES":
                tools.append("contactar_cliente")
            perms = {"read": ["company_knowledge", f"{dep.lower()}_data"], "write": ["drafts", "tasks"],
                     "restricted": org_data.RESTRICTED}
            mgr = None if aid in ("ceo", "orchestrator") else ("ceo" if is_mgr else managers.get(dep))
            ext = next(d[2] for d in org_data.DEPARTMENTS if d[0] == dep) if is_mgr else None
            c.execute(
                "INSERT INTO agents(id,name,department,position,role,instructions,personality,style,language,model,"
                "temperature,voice,tools,permissions,manager_id,is_manager,autonomy,max_concurrent,max_depth,timeout_s,"
                "status,activity,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (aid, name, dep, pos, role, "", pers, style, "es", None, 0.4, voices.get(dep, ""),
                 db.jdump(tools), db.jdump(perms), mgr, 1 if is_mgr else 0, autonomy, 1,
                 2, 240, "IDLE", "Disponible", _now(), _now()))
            if is_mgr:
                c.execute("UPDATE departments SET manager_id=? WHERE code=?", (aid, dep))
        for k, v in config.DEFAULTS.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
    events.emit("company.seeded", details={"agents": len(org_data.AGENTS)})
    return True


# ---------------- Consultas ----------------
def get(agent_id: str) -> Optional[Dict[str, Any]]:
    return db.one("SELECT * FROM agents WHERE id=?", (agent_id,))


def department(code: str) -> Optional[Dict[str, Any]]:
    return db.one("SELECT * FROM departments WHERE code=?", (code,))


def departments() -> List[Dict[str, Any]]:
    return db.query("SELECT * FROM departments ORDER BY extension")


def by_department(code: str) -> List[Dict[str, Any]]:
    return db.query("SELECT * FROM agents WHERE department=? ORDER BY is_manager DESC, name", (code,))


def resolve_department(text: str) -> Optional[str]:
    """Convierte «ventas», «Sales», «200», «@Marketing» en un código de departamento."""
    t = _norm(text).strip("@ ").strip()
    if not t:
        return None
    for d in departments():
        if t in (_norm(d["code"]), _norm(d["name"]), d["extension"]):
            return d["code"]
    aliases = {"ceo": "EXECUTIVE", "direccion": "EXECUTIVE", "recepcion": "RECEPTION", "support": "SUPPORT",
               "soporte": "SUPPORT", "atencion": "SUPPORT", "research": "RESEARCH", "rrhh": "HR", "hr": "HR",
               "admin": "ADMIN", "administracion": "ADMIN", "development": "DEVELOPMENT", "desarrollo": "DEVELOPMENT",
               "operations": "OPERATIONS", "operaciones": "OPERATIONS", "finance": "FINANCE", "finanzas": "FINANCE",
               "sales": "SALES", "ventas": "SALES", "marketing": "MARKETING", "investigacion": "RESEARCH",
               "reception": "RECEPTION", "recursos": "HR", "web": "WEB", "webs": "WEB", "pagina": "WEB", "website": "WEB",
               "video": "VIDEO", "videos": "VIDEO", "reels": "VIDEO", "audiovisual": "VIDEO", "diseno": "DESIGN",
               "design": "DESIGN", "logo": "DESIGN", "marca": "DESIGN", "branding": "DESIGN", "publicidad": "ADS",
               "anuncios": "ADS", "ads": "ADS", "advertising": "ADS", "redes": "SOCIAL", "social": "SOCIAL",
               "instagram": "SOCIAL", "tiktok": "SOCIAL", "empleo": "HR", "trabajo": "HR",
               "seleccion": "HR", "factura": "ADMIN", "facturas": "ADMIN"}
    return aliases.get(t.split()[0])


def department_of_ext(ext: str) -> Optional[str]:
    r = db.one("SELECT code FROM departments WHERE extension=?", (str(ext),))
    return r["code"] if r else None


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def available(agent: Dict[str, Any]) -> bool:
    if not agent or not agent["active"] or agent["paused"]:
        return False
    dep = department(agent["department"])
    return bool(dep) and not dep["paused"]


def select_agent(dep_code: str, text: str) -> Optional[Dict[str, Any]]:
    """Elige el agente más adecuado del departamento por afinidad de su puesto/rol con la tarea,
    teniendo en cuenta la carga actual. Determinista y sin coste de modelo."""
    words = {w for w in re.findall(r"\w+", _norm(text)) if len(w) > 3}
    best, best_score = None, -1e9
    for a in by_department(dep_code):
        if not available(a):
            continue
        prof = {w for w in re.findall(r"\w+", _norm(a["position"] + " " + a["role"])) if len(w) > 3}
        load = db.scalar("SELECT COUNT(*) FROM tasks WHERE agent_id=? AND status IN ('PENDING','ASSIGNED','IN_PROGRESS','REVIEW','WAITING')", (a["id"],))
        score = len(words & prof) * 3 - load * 1.5 + (0.5 if a["is_manager"] else 0)
        if score > best_score:
            best, best_score = a, score
    return best


def set_status(agent_id: Optional[str], status: str, activity: str = "") -> None:
    if not agent_id:
        return
    db.execute("UPDATE agents SET status=?, activity=?, updated_at=? WHERE id=?", (status, activity[:160], _now(), agent_id))
    a = get(agent_id)
    events.emit("agent.status", agent=agent_id, department=a["department"] if a else None,
                data={"status": status, "activity": activity[:160]})


def refresh_idle(agent_id: Optional[str]) -> None:
    if not agent_id:
        return
    a = get(agent_id)
    if not a:
        return
    busy = db.scalar("SELECT COUNT(*) FROM tasks WHERE agent_id=? AND status IN ('IN_PROGRESS','REVIEW')", (agent_id,))
    if busy:
        return
    if not a["active"] or a["paused"]:
        set_status(agent_id, "OFFLINE", "Pausado" if a["paused"] else "Desactivado")
    else:
        waiting = db.scalar("SELECT COUNT(*) FROM tasks WHERE agent_id=? AND status='WAITING'", (agent_id,))
        set_status(agent_id, "WAITING" if waiting else "IDLE", "Esperando a otro departamento" if waiting else "Disponible")


# ---------------- Permisos ----------------
def can_use(agent: Dict[str, Any], tool: str) -> bool:
    if tool not in TOOLS or TOOLS[tool]["level"] >= 5:
        return False
    return tool in db.jload(agent["tools"], [])


def check_tool(agent: Dict[str, Any], tool: str) -> str:
    """'allow' | 'approval' | 'deny'"""
    if tool not in TOOLS or TOOLS[tool]["level"] >= 5:
        return "deny"
    if tool not in db.jload(agent["tools"], []):
        return "deny"
    if TOOLS[tool]["level"] >= 4:
        return "approval"
    return "allow"


# ---------------- Prompts ----------------
def system_prompt(agent: Dict[str, Any]) -> str:
    dep = department(agent["department"])
    tools = db.jload(agent["tools"], [])
    tool_lines = "\n".join(f"- {t}: {TOOLS[t]['desc']}" for t in tools if t in TOOLS)
    others = ", ".join(f"{d['code']} ({d['name']})" for d in departments() if d["code"] != agent["department"])
    policies = "\n".join(f"- {p}" for p in org_data.COMPANY["policies"])
    extra = f"\nInstrucciones específicas del propietario:\n{agent['instructions']}\n" if agent.get("instructions") else ""
    return (
        f"Eres {agent['name']}, {agent['position']} del departamento {dep['name'] if dep else agent['department']} "
        f"de {org_data.COMPANY['name']}. Propietario: {org_data.COMPANY['owner']}.\n"
        f"Tu función: {agent['role']}\nPersonalidad: {agent['personality']}. Estilo: {agent['style']}.\n"
        f"Políticas obligatorias de la empresa:\n{policies}\n"
        f"Herramientas autorizadas:\n{tool_lines}\n"
        f"Otros departamentos a los que puedes pedir ayuda: {others}.\n{extra}"
        "Trabajas de verdad: tus entregables se guardan y los revisa un responsable. "
        "Si usas información de los documentos aportados, cítalos por su título."
    )


WORK_FORMAT = (
    'Responde SOLO con JSON con estas claves: {"status": "done" | "need_help" | "needs_approval", '
    '"deliverable": "entregable completo en Markdown (en español de España)", '
    '"summary": "resumen de 1-2 frases", '
    '"help_request": {"department": "CÓDIGO", "request": "qué necesitas exactamente"} o null, '
    '"sensitive_action": nombre de la herramienta sensible que haría falta ejecutar (p. ej. publicar_externo) o null, '
    '"memory": "un dato duradero y útil para la empresa, o null", "sources": ["títulos de documentos usados"]}. '
    'Usa need_help solo si de verdad te falta información de otro departamento. No inventes datos.'
)
