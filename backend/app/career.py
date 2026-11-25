"""MAX PROFESSIONAL TWIN — Career Vault (identidad CAREER).

Aislamiento (Identity Firewall):
- Base de datos SEPARADA (data/career.db). Ningún módulo de negocio (crm, phone, knowledge...) la importa ni la consulta.
- Todo acceso exige una sesión CAREER explícita; las sesiones de negocio nunca pueden leer el vault.
- Tres espacios de nombres lógicos: IT, NDT, SHARED. HYBRID es solo un modo de recuperación controlada, no un CV fusionado.
- Todo hecho lleva procedencia (CV/fecha) y estado: FROM_CV (sin confirmar), CONFIRMED (lo confirmó el usuario), CONFLICT.
- Nunca se inventan certificaciones ni experiencia: lo que falta se declara en `gaps()`.
"""
import re, secrets, sqlite3, time, unicodedata
from typing import Any, Dict, List, Optional

from . import config

DB_FILE = config.DATA_DIR / "career.db"
CV_IT = "CV_IT (IT_Maximiliano_Olmos.pdf)"
CV_NDT = "CV_NDT (English_CV_Maximiliano_Olmos_2026.pdf)"
PROFILES = ("IT", "NDT", "SHARED")
MODES = ("IT_PROFILE", "NDT_PROFILE", "HYBRID_PROFILE", "GENERAL_PROFILE")


class FirewallError(PermissionError):
    pass


def _c() -> sqlite3.Connection:
    c = sqlite3.connect(str(DB_FILE))
    c.row_factory = sqlite3.Row
    return c


# (perfil, categoría, texto, fuente)
SEED: List[tuple] = [
    # ---- SHARED
    ("SHARED", "identidad", "Maximiliano Olmos Sánchez. Disponibilidad: busca empleo activamente desde octubre 2025 y puede empezar de inmediato.", CV_NDT),
    ("SHARED", "preferencias", "Dispuesto a reubicarse (el CV IT indica Grecia / UE; el CV NDT indica disposición general).", CV_IT + " + " + CV_NDT),
    ("SHARED", "idiomas", "Español: nativo.", CV_IT + " + " + CV_NDT),
    ("SHARED", "idiomas", "Inglés: el CV IT indica B2; el CV NDT indica C1 (CONFLICTO: confirmar nivel real).", CV_IT + " + " + CV_NDT),
    ("SHARED", "idiomas", "Alemán: el CV IT indica A1; el CV NDT indica A1–A2 (confirmar nivel real).", CV_IT + " + " + CV_NDT),
    ("SHARED", "otros", "Carné de conducir B.", CV_NDT),
    ("SHARED", "habilidades blandas", "Pensamiento analítico y estructurado, fiabilidad, resolución de problemas, trabajo en equipo, comunicación clara.", CV_NDT),
    # ---- NDT
    ("NDT", "empleo", "SR Technics (Kloten, Zúrich), 11.2024–10.2025, NDT Specialist: ensayos no destructivos en componentes de aviación, interpretación de resultados, informes NDT con ingeniería y QA.", CV_NDT),
    ("NDT", "empleo", "PREMONOR (Lieja, Bélgica), 09.2024, QA/QC Supervisor: inspección visual de soldaduras (VT) y controles de calidad en acero al carbono P11/P12 según API, con trazabilidad.", CV_NDT),
    ("NDT", "empleo", "Bureau Veritas (Madrid, España), 02.2024–09.2024, Internal Audit Supervisor: supervisión de soldadura y montaje estructural en la reforma del Camp Nou (Barcelona), informes de inspección y trazabilidad.", CV_NDT),
    ("NDT", "empleo", "PLD Space (Elche, España), 04.2023–02.2024, NDT Specialist, proyecto Miura 1: radiografía digital (RX), líquidos penetrantes (PT), tratamiento térmico, VT óptico y endoscópico, electropulido, metalografía, ISO/QA.", CV_NDT),
    ("NDT", "empleo", "CONUAR S.A. (Buenos Aires), 04.2016–12.2022, NDT Inspector: PT y partículas magnéticas (MT) en espacios confinados, informes y gestión de no conformidades.", CV_NDT),
    ("NDT", "empleo", "MOTOMECANICA (Buenos Aires), 01.2011–03.2016, NDT Inspector: VT, MT fluorescente en bancos de ensayo, informes y no conformidades.", CV_NDT),
    ("NDT", "empleo", "ENOD SRL (Buenos Aires), 12.2006–12.2010, NDT Assistant: apoyo en VT, PT, MT, UT, RT y radiografía gamma en proyectos por Argentina.", CV_NDT),
    ("NDT", "formación", "Operador de equipos de radiación, Universidad de Santiago de Compostela, 02.2023–04.2023.", CV_NDT),
    ("NDT", "formación", "Técnico en instalación de telecomunicaciones (equivalencia oficial española), 02.2021.", CV_NDT),
    ("NDT", "formación", "Técnico electrónico, EET N°2, Buenos Aires, 2003–2006.", CV_NDT),
    ("NDT", "certificaciones", "El CV IT menciona 'Industrial Radiography (NDT)', 'ISO 9001 Internal Auditor' y 'Electronics Technician'. NO consta organismo emisor, nivel (p.ej. EN ISO 9712/ASNT), fecha ni vigencia: no afirmar que estén vigentes.", CV_IT),
    ("NDT", "métodos", "Experiencia declarada en VT, PT, MT, RT (incl. digital y gamma), UT (como asistente, 2006–2010). Cualificación/certificación por método: sin datos en los CV.", CV_NDT),
    ("NDT", "herramientas", "SAP, MatLab/LabVIEW, paquete Office, IA: manejo seguro / buen conocimiento (autoevaluación del CV).", CV_NDT),
    ("NDT", "calidad", "Medición y control de calidad según planos técnicos; análisis de desviaciones y medidas correctivas; trazabilidad e informes para auditoría.", CV_NDT),
    # ---- IT
    ("IT", "proyectos", "Desarrollo independiente 2024–2026: 5 apps iOS publicadas (ENODEUS, CARBONUXIS, LEBENSLAUFY, TOMAGUA, ISLAND CREW); versiones Android en pruebas. Ciclo completo: concepto, UX, desarrollo, testing, publicación y feedback.", CV_IT),
    ("IT", "empleo", "SR Technics (MRO aviación), 2024–2026, Customer Service & Spare Parts: coordinación de peticiones técnicas de repuestos, comunicación con ingenieros y clientes, seguimiento de tickets hasta cierre.", CV_IT),
    ("IT", "empleo", "Bureau Veritas, Departamento de Calidad, 2023–2024: documentación de cumplimiento y procedimientos ISO, preparación de auditorías.", CV_IT),
    ("IT", "empleo", "PLD Space (aeroespacial), 2019–2023, NDT Inspector / Calidad: radiografía industrial en componentes de cohete, informes y trazabilidad.", CV_IT),
    ("IT", "competencias", "Soporte técnico al cliente, resolución de incidencias, desarrollo móvil y web, QA de software, seguridad IT/web, aseguramiento de calidad ISO 9001, documentación técnica, product ownership.", CV_IT),
    ("IT", "perfil", "Roles objetivo: Indie Hacker / Digital Product Developer, Technical Customer Support, IT Support. Turnos rotativos y fecha de inicio por confirmar.", CV_IT),
    ("IT", "afirmaciones", "El CV IT afirma '7+ años técnicos' y '3 líderes de industria'. Sin detalle verificable: usar con cautela.", CV_IT),
    ("IT", "límites", "Android: solo en pruebas (no publicado). No hay empleo profesional como desarrollador de software; el desarrollo es independiente/autónomo.", CV_IT),
]

# Discrepancias entre CVs que el usuario debe resolver (nunca se "arreglan" solas).
CONFLICTS = [
    ("PLD Space", "CV IT: NDT Inspector 2019–2023. CV NDT: NDT Specialist 04.2023–02.2024 (y CONUAR 2016–2022 en Argentina).", "Confirmar fechas reales."),
    ("Bureau Veritas", "CV IT: Departamento de Calidad 2023–2024. CV NDT: Internal Audit Supervisor 02.2024–09.2024.", "Confirmar rol y fechas."),
    ("SR Technics", "CV IT: Customer Service & Spare Parts 2024–2026. CV NDT: NDT Specialist 11.2024–10.2025.", "Confirmar si fueron roles distintos y sus fechas."),
    ("Inglés", "CV IT: B2. CV NDT: C1.", "Confirmar nivel (afecta a entrevistas)."),
    ("Alemán", "CV IT: A1. CV NDT: A1–A2.", "Confirmar nivel."),
]


def init() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _c() as c:
        c.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY AUTOINCREMENT, profile TEXT NOT NULL, category TEXT, text TEXT NOT NULL, "
                  "source TEXT, status TEXT NOT NULL DEFAULT 'FROM_CV', note TEXT, ts REAL)")
        c.execute("CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, action TEXT, detail TEXT)")
        if c.execute("SELECT COUNT(*) FROM facts").fetchone()[0] == 0:
            for p, cat, t, src in SEED:
                st = "CONFLICT" if "CONFLICTO" in t else "FROM_CV"
                c.execute("INSERT INTO facts(profile,category,text,source,status,ts) VALUES(?,?,?,?,?,?)", (p, cat, t, src, st, time.time()))
            c.execute("INSERT INTO audit(ts,action,detail) VALUES(?,?,?)", (time.time(), "seed", f"{len(SEED)} hechos desde 2 CV"))


def _audit(action: str, detail: str) -> None:
    with _c() as c:
        c.execute("INSERT INTO audit(ts,action,detail) VALUES(?,?,?)", (time.time(), action, detail[:300]))


# ------------------------------------------------------------- sesiones / firewall
_SESSIONS: Dict[str, Dict[str, Any]] = {}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


IT_KW = ["software", "developer", "desarrollador", "programador", "web ", "webdev", "frontend", "backend", "python", "javascript", "swift", "ios", "android",
         "app ", "mobile", "devops", "it support", "technical support", "soporte tecnico", "helpdesk", "programmer", "full stack", "fullstack", "ingeniero de software", "software engineer"]
NDT_KW = ["ndt", "ensayos no destructivos", "inspector", "inspection", "radiograph", "radiograf", "ultrason", "penetrant", "particulas magneticas", "magnetic particle",
          "weld", "solda", "qa/qc", "qaqc", "quality", "calidad", "audit", "iso 9001", "aerospace", "aeronaut", "mro", "non-destructive", "zerstoerungsfrei", "pruefer", "prüfer"]
AMBIGUOUS_KW = ["electronic", "electronica", "technician", "tecnico"]


def route(position: str = "", context: str = "", explicit: Optional[str] = None) -> Dict[str, Any]:
    """Decide el perfil. La voz NUNCA decide identidad. Con duda -> pregunta."""
    if explicit:
        e = explicit.upper()
        if e not in MODES:
            raise ValueError("modo desconocido")
        return {"mode": e, "confidence": 1.0, "reason": "selección explícita del usuario", "ask": False}
    text = " " + _norm(position + " " + context) + " "
    it = [k for k in IT_KW if k in text]
    nd = [k for k in NDT_KW if re.search(r"(?<![a-z])" + re.escape(k), text)]
    if it and nd:
        return {"mode": "HYBRID_PROFILE", "confidence": 0.7, "reason": f"señales IT {it[:3]} y NDT {nd[:3]}", "ask": True}
    if it:
        return {"mode": "IT_PROFILE", "confidence": 0.85, "reason": f"señales IT {it[:3]}", "ask": False}
    if nd:
        return {"mode": "NDT_PROFILE", "confidence": 0.85, "reason": f"señales NDT/calidad {nd[:3]}", "ask": False}
    amb = [k for k in AMBIGUOUS_KW if k in text]
    return {"mode": "GENERAL_PROFILE", "confidence": 0.3, "ask": True,
            "reason": "puesto ambiguo (" + ", ".join(amb) + ")" if amb else "sin señales claras: preguntar qué perfil usar"}


def start_session(position: str = "", context: str = "", explicit: Optional[str] = None, identity: str = "CAREER") -> Dict[str, Any]:
    if identity != "CAREER":
        raise FirewallError("el vault profesional solo se abre con una sesión CAREER explícita")
    init()
    r = route(position, context, explicit)
    sid = secrets.token_hex(8)
    s = {"id": sid, "identity": "CAREER", "mode": r["mode"], "position": position, "ts": time.time(), "route": r}
    _SESSIONS[sid] = s
    _audit("session.start", f"{sid} {r['mode']} ({r['reason']})")
    return s


def switch(sid: str, mode: str) -> Dict[str, Any]:
    s = _guard(sid)
    if mode.upper() not in MODES:
        raise ValueError("modo desconocido")
    s["mode"] = mode.upper()
    _audit("session.switch", f"{sid} -> {s['mode']}")
    return s


def end_session(sid: str) -> None:
    _SESSIONS.pop(sid, None)
    _audit("session.end", sid)


def _guard(sid: Optional[str]) -> Dict[str, Any]:
    s = _SESSIONS.get(sid or "")
    if not s or s.get("identity") != "CAREER":
        raise FirewallError("acceso al vault profesional denegado: no hay sesión CAREER válida")
    return s


# ------------------------------------------------------------- recuperación
def _ns(mode: str) -> List[str]:
    return {"IT_PROFILE": ["IT", "SHARED"], "NDT_PROFILE": ["NDT", "SHARED"], "HYBRID_PROFILE": ["IT", "NDT", "SHARED"], "GENERAL_PROFILE": ["SHARED"]}[mode]


def retrieve(sid: str, question: str, k: int = 5) -> List[Dict[str, Any]]:
    s = _guard(sid)
    q = {w for w in re.findall(r"\w{3,}", _norm(question))}
    with _c() as c:
        rows = c.execute(f"SELECT * FROM facts WHERE profile IN ({','.join('?' * len(_ns(s['mode'])))})", _ns(s["mode"])).fetchall()
    out = []
    for r in rows:
        score = len(q & set(re.findall(r"\w{3,}", _norm(r["text"] + " " + (r["category"] or "")))))
        if score:
            out.append({"id": r["id"], "profile": r["profile"], "category": r["category"], "text": r["text"], "source": r["source"], "status": r["status"], "score": score})
    out.sort(key=lambda x: -x["score"])
    return out[:k]


def list_facts(sid: str, profile: Optional[str] = None) -> List[Dict[str, Any]]:
    _guard(sid)
    with _c() as c:
        rows = c.execute("SELECT * FROM facts" + (" WHERE profile=?" if profile else "") + " ORDER BY profile,category,id", (profile,) if profile else ()).fetchall()
    return [dict(r) for r in rows]


def set_status(sid: str, fid: int, status: str, text: Optional[str] = None) -> None:
    _guard(sid)
    if status not in ("CONFIRMED", "FROM_CV", "CONFLICT", "REJECTED"):
        raise ValueError("estado inválido")
    with _c() as c:
        c.execute("UPDATE facts SET status=?, text=COALESCE(?,text) WHERE id=?", (status, text, fid))
    _audit("fact.status", f"{fid} -> {status}")


def add_fact(sid: str, profile: str, category: str, text: str, source: str = "usuario") -> int:
    _guard(sid)
    if profile not in PROFILES:
        raise ValueError("perfil inválido")
    with _c() as c:
        cur = c.execute("INSERT INTO facts(profile,category,text,source,status,ts) VALUES(?,?,?,?,'CONFIRMED',?)", (profile, category, text, source, time.time()))
    _audit("fact.add", f"{profile}/{category}")
    return cur.lastrowid


def gaps(sid: str) -> List[str]:
    """Datos que NO están en ninguno de los dos CV (no inventar)."""
    _guard(sid)
    return ["Organismo, nivel y vigencia de cada certificación NDT (RT, PT, MT, UT, VT) y fecha de caducidad",
            "Autorización del empleador por método (employer authorization)",
            "Nivel real de inglés y alemán (los CV discrepan)",
            "Fechas y roles reales de PLD Space, Bureau Veritas y SR Technics (los CV discrepan)",
            "Expectativa salarial y tipo de contrato deseado",
            "Experiencia profesional (con empleador) como desarrollador de software: los CV solo muestran desarrollo independiente",
            "Referencias (disponibles bajo petición según el CV)"]


def conflicts(sid: str) -> List[Dict[str, Any]]:
    """Discrepancias entre CV. Los valores originales NUNCA se sobrescriben; la resolución del usuario es un registro aparte."""
    _guard(sid)
    with _c() as c:
        c.execute("CREATE TABLE IF NOT EXISTS resolutions (id INTEGER PRIMARY KEY AUTOINCREMENT, tema TEXT, resolution TEXT, explanation TEXT, ts REAL)")
        res = {}
        for r in c.execute("SELECT * FROM resolutions ORDER BY id"):
            res.setdefault(r["tema"], []).append(dict(r))
    out = []
    for a, b, act in CONFLICTS:
        h = res.get(a, [])
        out.append({"tema": a, "detalle": b, "accion": act, "resolucion": h[-1]["resolution"] if h else None,
                    "explicacion": h[-1]["explanation"] if h else None, "historial": h, "estado": "RESUELTO" if h else "PENDIENTE"})
    return out


def resolve(sid: str, tema: str, resolution: str, explanation: str = "") -> None:
    _guard(sid)
    if tema not in {c[0] for c in CONFLICTS}:
        raise ValueError("conflicto desconocido")
    if not resolution.strip():
        raise ValueError("la resolución no puede estar vacía")
    conflicts(sid)
    with _c() as c:
        c.execute("INSERT INTO resolutions(tema,resolution,explanation,ts) VALUES(?,?,?,?)", (tema, resolution.strip()[:500], explanation[:500], time.time()))
    _audit("conflict.resolve", f"{tema}: {resolution[:120]}")


def career_prompt(sid: str, question: str) -> str:
    """Prompt para el LLM: solo hechos del perfil activo, con reglas anti-invención y transparencia."""
    s = _guard(sid)
    facts = retrieve(sid, question, 6)
    ev = "\n".join(f"- [{f['profile']}|{f['status']}] {f['text']} (fuente: {f['source']})" for f in facts) or "- (no hay hechos relevantes)"
    return (f"Eres el asistente profesional DECLARADO de Maximiliano (no te hagas pasar por él). Perfil activo: {s['mode']}.\n"
            "Responde SOLO con los hechos siguientes. Si algo no está, di que no consta y propón confirmarlo. "
            "No inventes certificaciones, vigencias, empleos, niveles de idioma ni logros. Los hechos FROM_CV aún no están confirmados por el usuario; "
            "los CONFLICT no deben afirmarse sin matizar.\n" + ev)


init()
