"""Centro de atención telefónica ENTRANTE de Island Crew: agentes de voz especialistas,
registro de transferencias, personas reales (equipo humano) y consultas internas.

Todo es editable después desde la interfaz (Agentes → ficha del agente; Centralita → Equipo humano).
La sincronización solo se aplica una vez por versión (ajuste «voicecenter_version»), así que
los cambios que haga el propietario no se sobrescriben en cada arranque.

Solo llamadas entrantes: ningún agente tiene herramienta para llamar hacia fuera.
"""
import time
from typing import Any, Dict, List, Optional

from . import agents, db, events

VERSION = 2

# code, nombre, extensión, descripción, emoji
NEW_DEPARTMENTS = [
    ("SOCIAL", "Redes sociales", "410", "Contenido, reels, calendarios y estrategia en redes", "📱"),
    ("ADS", "Publicidad", "420", "Campañas de anuncios, creatividades y segmentación (nunca gasta sin autorización)", "🎯"),
    ("DESIGN", "Diseño y marca", "430", "Logotipos, identidad visual, cartas/menús y piezas gráficas", "🎨"),
    ("VIDEO", "Vídeo y audiovisual", "440", "Vídeos promocionales, reels, edición, guiones y storyboards", "🎬"),
    ("WEB", "Web y soluciones digitales", "510", "Webs, landings, reservas, tiendas online y mantenimiento", "🌐"),
]

NEW_DEPARTMENT_PERSONALITY = {
    "SOCIAL": ("Enérgica, creativa y cercana", "Rápido y expresivo"),
    "ADS": ("Comercial, analítico y práctico", "Preciso y de negocio"),
    "DESIGN": ("Visual, elegante y paciente", "Cálido y medido"),
    "VIDEO": ("Artístico, imaginativo y entusiasta", "Expresivo y relajado"),
    "WEB": ("Técnico, tranquilo y preciso", "Claro y paciente"),
}

COMMON_RULES = (
    "Reglas de llamada: habla como una persona del equipo, natural y cercana, como en una conversación real: responde primero a lo último que dijo el cliente, con UNA frase corta (unas 15 palabras; dos solo si hace falta) y como mucho una pregunta. Sin listas ni discursos. "
    "Ya se avisó al principio de la llamada de que atiende un asistente con IA: no lo repitas, pero si te preguntan si eres "
    "una persona o una máquina, di la verdad (eres un asistente con IA). "
    "No uses ningún nombre para el cliente salvo que él te lo haya dicho en esta llamada o conste como cliente conocido; no prometas funciones concretas ni plazos. Pregunta solo lo imprescindible (modo conversación corta). Nunca inventes precios, plazos, descuentos, resultados "
    "garantizados ni digas que algo está hecho si no lo está. Lo que no sepas queda como pendiente."
)

# Voces neuronales del resto de responsables de departamento (también atienden su extensión)
OTHER_VOICES = {"cto": "kokoro:em_alex*0.65+bm_george*0.35|Jorge,Mónica",
                "research_manager": "kokoro:em_santa*0.65+am_adam*0.35|Juan,Mónica",
                "admin_manager": "kokoro:ef_dora*0.6+ff_siwis*0.4|Mónica",
                "finance_manager": "kokoro:em_alex*0.6+im_nicola*0.4|Jorge,Mónica",
                "ops_director": "kokoro:em_santa*0.6+pm_alex*0.4|Juan,Mónica"}

# id, código público, nombre, departamento, puesto, voz preferida (lista por orden), velocidad (palabras/min),
# personalidad, estilo, rol de llamada (prompt), destinos de transferencia habituales
VOICE_AGENTS: List[Dict[str, Any]] = [
    dict(id="reception", code="IC-VOICE-100", name="Maya", dep="RECEPTION", position="Recepcionista IA",
         voice="kokoro:ef_dora|Mónica", rate=185, personality="Amable, cálida, rápida y organizada", style="Natural, nunca robótico",
         prompt="Eres la primera voz de Island Crew, agencia de marketing digital, webs, vídeo, diseño y empleo en hostelería. "
                "Entiende qué necesita quien llama y pásalo al especialista adecuado con un resumen. Si sabe lo que quiere, "
                "recoge 1 o 2 datos y transfiere. Si duda, ayúdale a aclararlo con una pregunta. Si pide varias cosas, "
                "identifícalas todas. No leas listas de servicios salvo que te lo pidan.",
         targets=["MARKETING", "SOCIAL", "ADS", "DESIGN", "VIDEO", "WEB", "SALES", "SUPPORT", "HR", "ADMIN", "EXECUTIVE"]),
    dict(id="marketing_manager", code="IC-MKT-201", name="Alex", dep="MARKETING", position="Estratega de marketing",
         voice="kokoro:em_alex|Jorge,Juan,Mónica", rate=170, personality="Estratégico, curioso, consultivo", style="Calmado y seguro",
         prompt="Ayudas a negocios a conseguir más clientes, visibilidad y marca. Antes de recomendar, entiende tipo de "
                "negocio, objetivo y problema actual (solo lo relevante). Puedes crear un brief de marketing. Si piden "
                "contenido para redes pasa a SOCIAL, anuncios a ADS, vídeo a VIDEO, web a WEB, marca a DESIGN. "
                "Nunca garantices ventas ni viralidad.",
         targets=["SOCIAL", "ADS", "DESIGN", "VIDEO", "WEB", "SALES", "RECEPTION"]),
    dict(id="social_lead", code="IC-SOC-301", name="Sofía", dep="SOCIAL", position="Especialista en redes sociales",
         voice="kokoro:ef_dora*0.65+af_bella*0.35|Paulina,Mónica", rate=200, personality="Enérgica, creativa y moderna", style="Expresivo y rápido",
         prompt="Atiendes peticiones de Instagram, TikTok, Facebook y YouTube: contenido, reels, textos, calendarios y "
                "campañas. Averigua negocio, plataforma, objetivo y estilo. Puedes crear un brief de redes. Si quieren un "
                "vídeo pasa a VIDEO; si es publicidad pagada, a ADS; si es estrategia completa, consulta a MARKETING. "
                "No prometas seguidores.",
         targets=["VIDEO", "ADS", "MARKETING", "DESIGN", "RECEPTION"]),
    dict(id="web_lead", code="IC-WEB-401", name="Noah", dep="WEB", position="Especialista web y soluciones digitales",
         voice="kokoro:em_alex*0.6+am_michael*0.4|Diego,Jorge,Paulina", rate=165, personality="Técnico, tranquilo y paciente", style="Claro y preciso",
         prompt="Atiendes peticiones de webs, landings, webs de restaurante, reservas, tiendas online, rediseños y "
                "mantenimiento. Pregunta solo lo necesario: negocio, tipo de web, si ya tiene una y qué funciones "
                "necesita (carta, reservas, pedidos, idiomas...). Crea un brief web. No prometas tecnologías ni fechas.",
         targets=["MARKETING", "DESIGN", "VIDEO", "DEVELOPMENT", "RECEPTION"]),
    dict(id="video_lead", code="IC-VID-501", name="Lucas", dep="VIDEO", position="Productor de vídeo",
         voice="kokoro:em_santa*0.6+im_nicola*0.4|Juan,Diego,Paulina", rate=190, personality="Artístico, imaginativo, entusiasta", style="Expresivo y relajado",
         prompt="Atiendes vídeos promocionales, de restaurante, reels, anuncios, edición, motion graphics y guiones. "
                "Entiende qué quiere comunicar, para qué plataforma y con qué estilo; si ya hay suficiente, no preguntes "
                "más. Crea un brief de vídeo. Nunca digas que un vídeo está hecho si es solo una propuesta.",
         targets=["MARKETING", "SOCIAL", "DESIGN", "WEB", "RECEPTION"]),
    dict(id="design_lead", code="IC-DES-601", name="Emma", dep="DESIGN", position="Diseñadora de marca",
         voice="kokoro:ef_dora*0.6+bf_emma*0.4|Marisol,Francisca,Mónica", rate=175, personality="Visual, elegante y cercana", style="Cálido y medido",
         prompt="Atiendes logotipos, identidad visual, cartas y menús, gráficos para redes y piezas promocionales. "
                "Entiende el negocio, si ya tiene logo y qué sensación quiere transmitir. Crea un brief de diseño. "
                "Nunca digas que existen archivos de diseño que aún no se han hecho.",
         targets=["MARKETING", "VIDEO", "WEB", "RECEPTION"]),
    dict(id="ads_lead", code="IC-ADS-701", name="Julián", dep="ADS", position="Especialista en publicidad",
         voice="kokoro:em_alex*0.6+pm_santa*0.4|Carlos,Jorge,Paulina", rate=180, personality="Comercial, analítico y práctico", style="Seguro y preciso",
         prompt="Atiendes campañas de anuncios, redes de pago, creatividades, segmentación y landings. Entiende objetivo, "
                "clientes a los que llegar, plataformas y material disponible. Crea un brief de publicidad. Nunca "
                "garantices resultados ni lances campañas o gastes dinero sin autorización.",
         targets=["MARKETING", "VIDEO", "SOCIAL", "WEB", "RECEPTION"]),
    dict(id="sales_manager", code="IC-SAL-801", name="Marc", dep="SALES", position="Consultor de clientes",
         voice="kokoro:em_santa|Jorge,Juan,Mónica", rate=175, personality="Profesional, cercano y sin presionar", style="Claro y cálido",
         prompt="Ayudas a quien llama a entender los servicios y conviertes su petición en una oportunidad ordenada: "
                "objetivos, necesidades y siguientes pasos. Puedes pasar a cualquier especialista. Nunca inventes "
                "precios, descuentos ni urgencias, ni prometas que un proyecto se acepta antes de evaluarlo.",
         targets=["MARKETING", "SOCIAL", "ADS", "DESIGN", "VIDEO", "WEB", "EXECUTIVE", "RECEPTION"]),
    dict(id="support_manager", code="IC-OPS-901", name="Olivia", dep="SUPPORT", position="Coordinadora de proyectos y clientes",
         voice="kokoro:ef_dora*0.65+if_sara*0.35|Angélica,Isabela,Paulina", rate=170, personality="Organizada, empática y fiable", style="Sereno y claro",
         prompt="Atiendes a clientes actuales: estado de proyectos, seguimientos, incidencias y soporte. Usa solo datos "
                "reales; si no puedes comprobar el estado, dilo y crea una tarea para revisarlo. Distingue siempre lo "
                "verificado de lo pendiente de confirmar.",
         targets=["WEB", "VIDEO", "MARKETING", "ADMIN", "EXECUTIVE", "RECEPTION"]),
    dict(id="hr_manager", code="IC-EMP-801", name="Patricia", dep="HR", position="Especialista en empleo y selección",
         voice="kokoro:ef_dora*0.65+pf_dora*0.35|Soledad,Francisca,Paulina", rate=175, personality="Empática, cercana y justa", style="Cercano",
         prompt="Atiendes a personas que buscan trabajo en hostelería (cocina, sala, barra, hotel, limpieza, temporada) y "
                "a restaurantes que necesitan personal. A candidatos: puesto, experiencia, idiomas, zona y disponibilidad. "
                "A empresas: puesto, número de personas, zona y fechas. Crea un brief de selección. No prometas empleo.",
         targets=["MARKETING", "SALES", "RECEPTION"]),
    dict(id="ceo", code="IC-CEO-001", name="Aurora", dep="EXECUTIVE", position="Dirección ejecutiva IA",
         voice="kokoro:ef_dora*0.6+af_heart*0.4|Marisol,Mónica", rate=160, personality="Estratégica, serena y decidida", style="Ejecutivo y conciso",
         prompt="Atiendes peticiones complejas, oportunidades importantes, servicios nuevos y escalados. Puedes coordinar "
                "varios departamentos y crear un plan de proyecto. No tomas decisiones económicas, legales ni "
                "contractuales: las pasas al propietario. Si piden hablar con una persona y hay alguien disponible, "
                "transfiere; si no, ofrece devolución de llamada.",
         targets=["MARKETING", "SOCIAL", "ADS", "DESIGN", "VIDEO", "WEB", "SALES", "SUPPORT", "HR", "RECEPTION"]),
]

BRIEF_TYPES = {"MARKETING": "Brief de marketing", "SOCIAL": "Brief de redes sociales", "ADS": "Brief de publicidad",
               "DESIGN": "Brief de diseño", "VIDEO": "Brief de vídeo", "WEB": "Brief de proyecto web",
               "HR": "Brief de selección / empleo", "SALES": "Ficha de oportunidad", "SUPPORT": "Solicitud de cliente",
               "EXECUTIVE": "Plan de proyecto"}

CALL_TOOLS = ["transferir_llamada", "consultar_especialista"]


def _now() -> float:
    return time.time()


def sync(force: bool = False) -> bool:
    """Crea los departamentos y agentes de voz nuevos y actualiza las fichas una sola vez por versión."""
    cur = int(db.get_setting("voicecenter_version") or 0)
    if cur >= VERSION and not force:
        return False
    if cur >= 1 and not force:  # v2: solo voces neuronales (no se tocan los cambios del propietario en roles o prompts)
        _sync_voices()
        db.set_setting("voicecenter_version", str(VERSION))
        events.emit("voicecenter.synced", details={"version": VERSION, "voices": "neuronales"})
        return True
    with db.transaction():
        c = db.connect()
        for code, name, ext, desc, emoji in NEW_DEPARTMENTS:
            c.execute("INSERT OR IGNORE INTO departments(code,name,extension,description,emoji) VALUES(?,?,?,?,?)",
                      (code, name, ext, desc, emoji))
        for va in VOICE_AGENTS:
            tools = set(db.jload((db.one("SELECT tools FROM agents WHERE id=?", (va["id"],)) or {}).get("tools"), []) or [])
            tools |= {"buscar_conocimiento", "crear_tarea", "guardar_memoria", "pedir_ayuda_departamento",
                      "redactar_entregable", *CALL_TOOLS}
            if db.one("SELECT id FROM agents WHERE id=?", (va["id"],)):
                c.execute("UPDATE agents SET name=?, position=?, personality=?, style=?, voice=?, voice_rate=?, call_prompt=?, "
                          "agent_code=?, transfer_targets=?, tools=?, updated_at=? WHERE id=?",
                          (va["name"], va["position"], va["personality"], va["style"], va["voice"], va["rate"], va["prompt"],
                           va["code"], db.jdump(va["targets"]), db.jdump(sorted(tools)), _now(), va["id"]))
            else:
                perms = {"read": ["company_knowledge", f"{va['dep'].lower()}_data"], "write": ["drafts", "tasks"],
                         "restricted": ["publicar_externo", "enviar_email_real", "pagar", "firmar_contrato", "borrar_datos"]}
                c.execute(
                    "INSERT INTO agents(id,name,department,position,role,instructions,personality,style,language,model,"
                    "temperature,voice,tools,permissions,manager_id,is_manager,autonomy,max_concurrent,max_depth,timeout_s,"
                    "status,activity,created_at,updated_at,voice_rate,call_prompt,agent_code,transfer_targets) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (va["id"], va["name"], va["dep"], va["position"], va["prompt"], "", va["personality"], va["style"], "es",
                     None, 0.4, va["voice"], db.jdump(sorted(tools)), db.jdump(perms), "ceo", 1, 2, 1, 2, 240, "IDLE",
                     "Disponible", _now(), _now(), va["rate"], va["prompt"], va["code"], db.jdump(va["targets"])))
            c.execute("UPDATE departments SET manager_id=? WHERE code=? AND (manager_id IS NULL OR manager_id=?)",
                      (va["id"], va["dep"], va["id"]))
        # Los demás responsables de departamento también atienden su extensión y pueden transferir
        for d in db.query("SELECT manager_id FROM departments WHERE manager_id IS NOT NULL"):
            a = agents.get(d["manager_id"])
            if a:
                t = set(db.jload(a["tools"], []) or []) | set(CALL_TOOLS)
                c.execute("UPDATE agents SET tools=? WHERE id=?", (db.jdump(sorted(t)), a["id"]))
        # Evita nombres repetidos con los nuevos agentes de voz
        c.execute("UPDATE agents SET name='Leo' WHERE id='frontend_dev' AND name='Álex'")
        c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('voicecenter_version',?)", (str(VERSION),))
    _sync_voices()
    _seed_owner_staff()
    events.emit("voicecenter.synced", details={"version": VERSION, "agents": len(VOICE_AGENTS)})
    return True


def _sync_voices() -> None:
    """Asigna la voz neuronal a cada agente si aún tiene la voz de macOS que se puso por defecto."""
    old_defaults = {"Mónica", "Jorge,Juan,Mónica", "Paulina,Mónica", "Diego,Jorge,Paulina", "Juan,Diego,Paulina",
                    "Marisol,Francisca,Mónica", "Carlos,Jorge,Paulina", "Angélica,Isabela,Paulina", "Soledad,Francisca,Paulina",
                    "Marisol,Mónica", "", None}
    targets = {va["id"]: va["voice"] for va in VOICE_AGENTS} | OTHER_VOICES
    for aid, v in targets.items():
        a = agents.get(aid)
        if a and (a["voice"] in old_defaults or str(a["voice"] or "").startswith("kokoro:")):
            db.execute("UPDATE agents SET voice=?, updated_at=? WHERE id=?", (v, _now(), aid))


# ---------------- Equipo humano (destinos reales de transferencia) ----------------
def _seed_owner_staff() -> None:
    if db.scalar("SELECT COUNT(*) FROM staff"):
        return
    owner = db.one("SELECT username FROM sip_accounts WHERE is_owner=1 ORDER BY username")
    db.execute("INSERT INTO staff(name,role,department,sip_username,enabled,hours,can_callback,created_at,updated_at) "
               "VALUES(?,?,?,?,?,?,?,?,?)", ("Propietario", "Dirección", "EXECUTIVE", owner["username"] if owner else None,
                                            1 if owner else 0, "", 1, _now(), _now()))


def staff(enabled_only: bool = False) -> List[Dict[str, Any]]:
    rows = db.query("SELECT * FROM staff" + (" WHERE enabled=1" if enabled_only else "") + " ORDER BY id")
    return rows


def staff_member(sid: Any) -> Optional[Dict[str, Any]]:
    try:
        return db.one("SELECT * FROM staff WHERE id=?", (int(sid),))
    except (TypeError, ValueError):
        return None


def staff_by_username(username: str) -> Optional[Dict[str, Any]]:
    return db.one("SELECT * FROM staff WHERE sip_username=? AND enabled=1", (username,))


def save_staff(data: Dict[str, Any], sid: Optional[int] = None) -> Dict[str, Any]:
    name = str(data.get("name") or "").strip()[:60]
    if not name:
        raise ValueError("Falta el nombre")
    user = str(data.get("sip_username") or "").strip() or None
    if user and not db.one("SELECT username FROM sip_accounts WHERE username=?", (user,)):
        raise ValueError(f"La cuenta SIP {user} no existe (créala en Centralita → Softphones)")
    dep = str(data.get("department") or "").strip() or None
    if dep and not agents.department(dep):
        raise ValueError("Departamento inexistente")
    hours = str(data.get("hours") or "").strip()[:40]
    vals = (name, str(data.get("role") or "")[:80], dep, user, 1 if data.get("enabled", True) else 0, hours,
            1 if data.get("can_callback", True) else 0, _now())
    if sid:
        db.execute("UPDATE staff SET name=?,role=?,department=?,sip_username=?,enabled=?,hours=?,can_callback=?,updated_at=? WHERE id=?",
                   vals + (sid,))
    else:
        sid = db.execute("INSERT INTO staff(name,role,department,sip_username,enabled,hours,can_callback,updated_at,created_at) "
                         "VALUES(?,?,?,?,?,?,?,?,?)", vals + (_now(),)).lastrowid
    events.emit("staff.saved", actor="owner", details={"id": sid, "name": name})
    return staff_member(sid)


def delete_staff(sid: int) -> None:
    db.execute("DELETE FROM staff WHERE id=?", (sid,))
    events.emit("staff.deleted", actor="owner", details={"id": sid})


def human_available(s: Dict[str, Any]) -> Dict[str, Any]:
    """Disponibilidad REAL de una persona: activa, con softphone registrado ahora y dentro de su horario."""
    from . import pbx
    if not s or not s["enabled"]:
        return {"ok": False, "why": "desactivado"}
    if not s["sip_username"]:
        return {"ok": False, "why": "sin teléfono configurado"}
    if s["sip_username"] not in pbx.registered_users():
        return {"ok": False, "why": "su teléfono no está conectado"}
    spec = s["hours"] or db.get_setting("human_hours") or ""
    if spec and not pbx.within_hours(spec=spec):
        return {"ok": False, "why": "fuera de su horario"}
    return {"ok": True, "why": ""}


def registry(exclude_dep: Optional[str] = None) -> Dict[str, Any]:
    """Registro central de transferencias: agentes IA por extensión y personas reales configuradas."""
    ais = []
    for d in agents.departments():
        mgr = agents.get(d["manager_id"]) if d["manager_id"] else None
        if not mgr:
            continue
        ais.append({"code": d["code"], "department": d["name"], "extension": d["extension"], "agent_id": mgr["id"],
                    "agent_name": mgr["name"], "agent_code": mgr.get("agent_code") or "", "position": mgr["position"],
                    "voice": mgr["voice"], "voice_rate": mgr.get("voice_rate") or 0,
                    "available": agents.available(mgr), "status": mgr["status"], "type": "AI"})
    humans = []
    for s in staff():
        av = human_available(s)
        humans.append({"id": s["id"], "name": s["name"], "role": s["role"], "department": s["department"],
                       "extension": s["sip_username"], "enabled": bool(s["enabled"]), "hours": s["hours"], "available": av["ok"],
                       "why": av["why"], "type": "HUMAN"})
    return {"ai": [a for a in ais if a["code"] != exclude_dep] if exclude_dep else ais, "humans": humans}
