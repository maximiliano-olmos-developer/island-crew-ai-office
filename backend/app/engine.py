"""Motor de tareas, orquestador, mensajería interna y ejecución de agentes."""
import asyncio
import re
import time
from typing import Any, Callable, Dict, List, Optional

from . import agents, config, db, events, knowledge, llm, org_data

ACTIVE = ("PENDING", "ASSIGNED", "IN_PROGRESS", "WAITING", "REVIEW", "APPROVAL_REQUIRED", "BLOCKED", "INBOX")
OPEN_RUNNABLE = ("PENDING", "ASSIGNED")
TERMINAL = ("COMPLETED", "FAILED", "CANCELLED")

_running: Dict[str, asyncio.Task] = {}
_worker: Optional[asyncio.Task] = None
_llm_online_cache = {"ts": 0.0, "online": False}
completion_hooks: List[Callable[[Dict[str, Any]], None]] = []


def now() -> float:
    return time.time()


# ======================= Registro / mensajería =======================
def log(task_id: str, text: str, level: str = "info") -> None:
    db.execute("INSERT INTO task_logs(task_id,ts,level,text) VALUES(?,?,?,?)", (task_id, now(), level, text[:2000]))
    events.emit("task.progress", task_id=task_id, data={"text": text[:300], "level": level})


def send_message(sender: str, recipient: str, type_: str, content: str, *, task_id: Optional[str] = None,
                 project_id: Optional[str] = None, department: Optional[str] = None, subject: str = "",
                 priority: int = 3, parent_id: Optional[str] = None, attachments: Optional[List[str]] = None) -> str:
    if type_ not in ("REQUEST", "RESPONSE", "DELEGATION", "STATUS_UPDATE", "BLOCKER", "RESULT", "REVIEW",
                     "APPROVAL_REQUEST", "APPROVAL", "ERROR"):
        raise ValueError("Tipo de mensaje no válido")
    if task_id:
        n = db.scalar("SELECT COUNT(*) FROM messages WHERE task_id=?", (task_id,))
        if n >= db.setting_int("max_messages_per_task"):
            raise RuntimeError("Límite de mensajes por tarea alcanzado")
    mid = db.next_id("MSG", 6)
    db.execute("INSERT INTO messages(id,task_id,project_id,sender,recipient,department,type,priority,ts,subject,content,attachments,status,parent_id) "
               "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (mid, task_id, project_id, sender, recipient, department, type_, priority, now(), subject[:200], content,
                db.jdump(attachments or []), "SENT", parent_id))
    events.emit("message.sent", actor=sender, department=department, task_id=task_id,
                details={"id": mid, "to": recipient, "type": type_, "subject": subject[:120]})
    return mid


# ======================= Tareas =======================
def get_task(task_id: str) -> Optional[Dict[str, Any]]:
    t = db.one("SELECT * FROM tasks WHERE id=?", (task_id,))
    if t:
        for k, d in (("depends_on", []), ("expected", []), ("sources", [])):
            t[k] = db.jload(t[k], d)
        t["review"] = db.jload(t["review"], t["review"])
    return t


def _set(task_id: str, **fields: Any) -> None:
    fields["updated_at"] = now()
    cols = ", ".join(f"{k}=?" for k in fields)
    db.execute(f"UPDATE tasks SET {cols} WHERE id=?", list(fields.values()) + [task_id])


def set_status(task_id: str, status: str, note: str = "", **fields: Any) -> None:
    t = db.one("SELECT status, agent_id, department FROM tasks WHERE id=?", (task_id,))
    if not t:
        return
    if status in TERMINAL:
        fields.setdefault("finished_at", now())
    _set(task_id, status=status, **fields)
    log(task_id, f"Estado: {t['status']} → {status}" + (f" · {note}" if note else ""))
    events.emit(f"task.{status.lower()}", task_id=task_id, agent=t["agent_id"], department=t["department"],
                details=note or None, data={"status": status})


def create_task(title: str, description: str = "", *, creator: str = "owner", department: Optional[str] = None,
                agent_id: Optional[str] = None, priority: int = 3, depends_on: Optional[List[str]] = None,
                parent_id: Optional[str] = None, root_id: Optional[str] = None, project_id: Optional[str] = None,
                depth: int = 0, kind: str = "WORK", expected: Optional[List[str]] = None, criteria: str = "",
                due_at: Optional[float] = None, chat_channel: Optional[str] = None) -> Dict[str, Any]:
    title = (title or "").strip()
    if len(title) < 3:
        raise ValueError("El título es obligatorio (mínimo 3 caracteres)")
    if priority not in (1, 2, 3, 4, 5):
        raise ValueError("La prioridad debe ser 1 (urgente) a 5 (opcional)")
    if department and not agents.department(department):
        raise ValueError(f"Departamento desconocido: {department}")
    if db.setting_int("emergency_stop") and creator != "owner":
        raise RuntimeError("Parada de emergencia activa: no se crean tareas automáticas")
    if root_id:
        n = db.scalar("SELECT COUNT(*) FROM tasks WHERE root_id=?", (root_id,))
        if n >= db.setting_int("max_tasks_per_root"):
            raise RuntimeError("Límite de tareas por proyecto alcanzado (protección anti-explosión)")
    # evitar duplicados activos idénticos
    dup = db.one("SELECT id FROM tasks WHERE title=? AND IFNULL(department,'')=IFNULL(?,'') AND IFNULL(parent_id,'')=IFNULL(?,'') AND status IN "
                 + str(ACTIVE), (title, department, parent_id))
    if dup and creator != "owner":
        raise RuntimeError(f"Ya existe una tarea activa idéntica ({dup['id']})")

    agent = agents.get(agent_id) if agent_id else None
    if agent_id and not agent:
        raise ValueError("Agente desconocido")
    if agent and not department:
        department = agent["department"]
    status = "PENDING"
    if kind == "WORK" and not agent:
        if department:
            agent = agents.select_agent(department, f"{title} {description}")
            status = "ASSIGNED" if agent else "BLOCKED"
        else:
            kind = "ROOT"  # sin departamento: lo planifica el orquestador
    if kind in ("ROOT", "REPORT") and not agent:
        agent = agents.get("orchestrator")
        department = "EXECUTIVE"
    tid = db.next_id("IC")
    ts = now()
    db.execute(
        "INSERT INTO tasks(id,title,description,creator,department,agent_id,priority,status,created_at,updated_at,due_at,"
        "depends_on,parent_id,root_id,project_id,depth,kind,expected,criteria,chat_channel) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (tid, title[:200], description, creator, department, agent["id"] if agent else None, priority, status, ts, ts, due_at,
         db.jdump(depends_on or []), parent_id, root_id or (None if kind == "ROOT" else None), project_id, depth, kind,
         db.jdump(expected or []), criteria, chat_channel))
    if kind == "ROOT" or not root_id:
        _set(tid, root_id=root_id or tid)
    log(tid, f"Creada por {creator}" + (f" · asignada a {agent['name']} ({agent['position']})" if agent else " · sin agente disponible"))
    events.emit("task.created", actor=creator, task_id=tid, department=department, agent=agent["id"] if agent else None,
                details={"title": title[:160], "kind": kind})
    if status == "BLOCKED":
        _set(tid, failure="No hay ningún agente activo en el departamento")
        events.emit("system.alert", task_id=tid, details=f"Tarea {tid} bloqueada: departamento sin agentes activos", outcome="warning")
    kick()
    return get_task(tid)


def cancel(task_id: str, by: str = "owner") -> None:
    t = get_task(task_id)
    if not t:
        raise KeyError("Tarea no encontrada")
    if t["status"] in TERMINAL:
        return
    job = _running.pop(task_id, None)
    if job:
        job.cancel()
    set_status(task_id, "CANCELLED", f"Cancelada por {by}")
    for ch in db.query("SELECT id FROM tasks WHERE parent_id=? AND status NOT IN ('COMPLETED','FAILED','CANCELLED')", (task_id,)):
        cancel(ch["id"], by)
    agents.refresh_idle(t["agent_id"])


def retry(task_id: str) -> None:
    t = get_task(task_id)
    if not t:
        raise KeyError("Tarea no encontrada")
    if t["status"] not in ("FAILED", "BLOCKED", "CANCELLED"):
        raise ValueError("Solo se pueden reintentar tareas fallidas, bloqueadas o canceladas")
    set_status(task_id, "PENDING", "Reintento manual", attempts=0, failure=None)
    if t["root_id"] and t["root_id"] != task_id:
        root = get_task(t["root_id"])
        if root and root["status"] in ("BLOCKED", "FAILED"):
            set_status(root["id"], "WAITING", "Subtarea reintentada")
    kick()


def reassign(task_id: str, agent_id: str) -> None:
    a = agents.get(agent_id)
    t = get_task(task_id)
    if not a or not t:
        raise KeyError("Tarea o agente no encontrado")
    if t["status"] in ("IN_PROGRESS", "REVIEW"):
        raise ValueError("No se puede reasignar mientras se ejecuta; cancélala o espera")
    old = t["agent_id"]
    _set(task_id, agent_id=agent_id, department=a["department"])
    if t["status"] in ("BLOCKED", "FAILED", "ASSIGNED", "PENDING", "INBOX"):
        set_status(task_id, "ASSIGNED", f"Reasignada a {a['name']}", failure=None, attempts=0)
    send_message("owner", agent_id, "DELEGATION", f"Te reasigno la tarea {task_id}: {t['title']}", task_id=task_id,
                 department=a["department"], subject="Reasignación")
    agents.refresh_idle(old)
    kick()


def decide_approval(task_id: str, approved: bool, feedback: str = "") -> None:
    t = get_task(task_id)
    if not t or t["status"] != "APPROVAL_REQUIRED":
        raise ValueError("La tarea no está pendiente de aprobación")
    send_message("owner", t["agent_id"] or "orchestrator", "APPROVAL",
                 ("APROBADO" if approved else "RECHAZADO") + (f": {feedback}" if feedback else ""), task_id=task_id,
                 department=t["department"], subject="Decisión del propietario")
    if approved:
        _set(task_id, approval_status="APPROVED")
        events.emit("approval.granted", actor="owner", task_id=task_id, details=t["approval_action"])
        _complete(get_task(task_id))
    else:
        _set(task_id, approval_status="REJECTED", review=db.jdump({"approved": False, "feedback": feedback or "Rechazado por el propietario"}))
        events.emit("approval.rejected", actor="owner", task_id=task_id, details=feedback)
        set_status(task_id, "PENDING", "Rechazada: se rehace con tus indicaciones", attempts=0)
        kick()


# ======================= Trabajador =======================
def kick() -> None:
    """Despierta el bucle del trabajador (si está en marcha)."""
    _wake.set() if _wake is not None else None


_wake: Optional[asyncio.Event] = None


async def llm_online(force: bool = False) -> bool:
    if not force and now() - _llm_online_cache["ts"] < 10:
        return _llm_online_cache["online"]
    st = await llm.status()
    online = st["online"] and any(m["name"] == llm.current_model() or m["name"].split(":")[0] == llm.current_model().split(":")[0]
                                  for m in st["models"])
    if online != _llm_online_cache["online"]:
        events.emit("system.llm", details="IA local disponible" if online else "IA local no disponible", outcome="ok" if online else "warning")
    _llm_online_cache.update(ts=now(), online=online)
    return online


def recover_on_start() -> int:
    """Recupera tareas interrumpidas por un cierre inesperado."""
    rows = db.query("SELECT id FROM tasks WHERE status IN ('IN_PROGRESS','REVIEW')")
    for r in rows:
        set_status(r["id"], "PENDING", "Recuperada tras reinicio")
    db.execute("UPDATE agents SET status='IDLE', activity='Disponible' WHERE active=1 AND paused=0")
    db.execute("UPDATE agents SET status='OFFLINE' WHERE active=0 OR paused=1")
    db.execute("UPDATE calls SET status='INTERRUPTED', ended_at=? WHERE status='ACTIVE'", (now(),))
    return len(rows)


def _deps_done(t: Dict[str, Any]) -> bool:
    deps = db.jload(t["depends_on"], [])
    if not deps:
        return True
    done = db.scalar(f"SELECT COUNT(*) FROM tasks WHERE status='COMPLETED' AND id IN ({','.join('?' * len(deps))})", deps)
    return done == len(deps)


async def worker_loop() -> None:
    global _wake
    _wake = asyncio.Event()
    while True:
        try:
            await _tick()
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001
            events.emit("system.error", details=f"Error del trabajador: {e}", outcome="error")
        try:
            await asyncio.wait_for(_wake.wait(), timeout=2.0)
        except asyncio.TimeoutError:
            pass
        _wake.clear()


async def _tick() -> None:
    for tid, job in list(_running.items()):
        if job.done():
            _running.pop(tid, None)
    if db.setting_int("emergency_stop"):
        return
    if db.setting_int("calls_priority") and db.scalar("SELECT COUNT(*) FROM calls WHERE status='ACTIVE'"):
        return  # con alguien al teléfono la IA se dedica a la llamada: las tareas nuevas esperan a que cuelgue
    capacity = max(1, db.setting_int("max_workers")) - len(_running)
    if capacity <= 0:
        return
    cands = db.query("SELECT * FROM tasks WHERE status IN ('PENDING','ASSIGNED') ORDER BY priority ASC, created_at ASC LIMIT 50")
    if not cands:
        return
    if not await llm_online():
        return
    for t in cands:
        if capacity <= 0:
            break
        if t["id"] in _running or not _deps_done(t):
            continue
        a = agents.get(t["agent_id"]) if t["agent_id"] else None
        if not a or not agents.available(a):
            continue
        busy = sum(1 for tid in _running if (db.scalar("SELECT agent_id FROM tasks WHERE id=?", (tid,)) == a["id"]))
        if busy >= a["max_concurrent"] and a["id"] != "orchestrator":
            continue
        _running[t["id"]] = asyncio.create_task(_run(t["id"]))
        capacity -= 1


async def _run(task_id: str) -> None:
    t = get_task(task_id)
    a = agents.get(t["agent_id"])
    try:
        if t["kind"] == "ROOT":
            await _plan(t, a)
        elif t["kind"] == "REPORT":
            await _report(t)
        else:
            await _execute(t, a)
    except asyncio.CancelledError:
        cur = get_task(task_id)
        if cur and cur["status"] in ("IN_PROGRESS", "REVIEW"):
            set_status(task_id, "PENDING", "Detenida (parada de emergencia o pausa)")
        agents.refresh_idle(a["id"])
        raise
    except llm.LLMUnavailable as e:
        set_status(task_id, "PENDING", f"IA no disponible: {e}")
        _llm_online_cache.update(ts=0.0)
        agents.set_status(a["id"], "ERROR", str(e)[:150])
    except asyncio.TimeoutError:
        _on_failure(task_id, a, "Tiempo de ejecución agotado")
    except Exception as e:  # noqa: BLE001
        _on_failure(task_id, a, f"{type(e).__name__}: {e}")
    finally:
        _running.pop(task_id, None)
        if a:
            agents.refresh_idle(a["id"])
        kick()


def _on_failure(task_id: str, agent: Dict[str, Any], reason: str) -> None:
    t = get_task(task_id)
    agents.set_status(agent["id"], "ERROR", reason[:150])
    events.emit("agent.error", agent=agent["id"], task_id=task_id, details=reason, outcome="error")
    if t["attempts"] <= db.setting_int("max_retries"):
        set_status(task_id, "PENDING", f"Fallo ({reason}); se reintenta")
    else:
        set_status(task_id, "FAILED", reason, failure=reason)
        _escalate(t, reason)


def _escalate(t: Dict[str, Any], reason: str) -> None:
    events.emit("system.alert", task_id=t["id"], details=f"Tarea {t['id']} fallida: {reason}. Necesita tu intervención.", outcome="error")
    try:
        send_message(t["agent_id"] or "system", "owner", "BLOCKER", f"No he podido completar «{t['title']}»: {reason}",
                     task_id=t["id"], department=t["department"], subject="Escalado al propietario", priority=1)
    except RuntimeError:
        pass
    if t["root_id"] and t["root_id"] != t["id"]:
        root = get_task(t["root_id"])
        if root and root["status"] not in TERMINAL:
            set_status(root["id"], "BLOCKED", f"Subtarea {t['id']} fallida", failure=reason)
    db.execute("UPDATE chat SET pending=0 WHERE task_id=?", (t["id"],))
    if t.get("chat_channel"):
        post_chat(t["chat_channel"], "system", f"⚠️ La tarea {t['id']} ha fallado: {reason}. Puedes reintentarla en Tareas.", task_id=t["id"])


# ======================= Orquestador =======================
def company_snapshot() -> str:
    counts = {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) n FROM tasks GROUP BY status")}
    agents_by = {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) n FROM agents GROUP BY status")}
    recent = db.query("SELECT id,title,status,department FROM tasks ORDER BY updated_at DESC LIMIT 8")
    lines = [f"Tareas por estado: {counts or 'ninguna'}", f"Agentes por estado: {agents_by}"]
    lines += [f"- {r['id']} [{r['status']}] {r['department']}: {r['title']}" for r in recent]
    return "\n".join(lines)


async def _plan(t: Dict[str, Any], orch: Dict[str, Any]) -> None:
    set_status(t["id"], "IN_PROGRESS", "El orquestador analiza la petición", started_at=now(), attempts=t["attempts"] + 1)
    agents.set_status(orch["id"], "THINKING", f"Planificando {t['id']}")
    deps = "\n".join(f"- {d['code']}: {d['name']} — {d['description']}" for d in agents.departments() if d["code"] != "EXECUTIVE")
    mem = knowledge.memories_for_agent(agents.get("ceo"), t["project_id"])
    mem_txt = "\n".join(f"- {m['content']}" for m in mem) or "(sin memorias)"
    prompt = (
        f"Petición del propietario ({t['id']}):\nTÍTULO: {t['title']}\nDETALLE: {t['description']}\n\n"
        f"Departamentos disponibles:\n{deps}\n\nEstado real de la empresa ahora:\n{company_snapshot()}\n\n"
        f"Memoria de la empresa:\n{mem_txt}\n\n"
        "Decide: si es una pregunta simple o una consulta de estado, respóndela tú directamente en \"reply\" "
        "(basándote SOLO en el estado real de arriba) y deja steps vacío. Si requiere trabajo, divídelo en 1 a 5 pasos, "
        "cada uno para UN departamento, con entregables concretos. depends_on contiene índices de pasos ANTERIORES "
        "cuyos resultados necesita ese paso.\n"
        'Responde SOLO JSON: {"reply": string|null, "project_name": string, "priority": 1-5, "steps": '
        '[{"department": "CÓDIGO", "title": string, "objective": string, "deliverables": [string], "depends_on": [int]}]}'
    )
    plan = await asyncio.wait_for(llm.chat_json(yield_to_calls_=True, messages=[{"role": "system", "content": agents.system_prompt(orch)},
                                                 {"role": "user", "content": prompt}], model=orch["model"], temperature=0.2),
                                  timeout=float(db.setting_int("llm_timeout_s")))
    _set(t["id"], model_calls=t["model_calls"] + 1)
    steps = plan.get("steps") or []
    valid_codes = {d["code"] for d in agents.departments()} - {"EXECUTIVE"}
    clean: List[Dict[str, Any]] = []
    for s in steps[:5]:
        code = agents.resolve_department(str(s.get("department", ""))) or str(s.get("department", "")).upper()
        if code not in valid_codes or not s.get("title"):
            continue
        deps_idx = [i for i in (s.get("depends_on") or []) if isinstance(i, int) and 0 <= i < len(clean)]
        clean.append({**s, "department": code, "depends_on": deps_idx})
    if not clean:
        reply = plan.get("reply") or "He analizado la petición pero no requiere trabajo de ningún departamento."
        _set(t["id"], deliverable=reply, summary=reply[:300])
        _complete(get_task(t["id"]))
        return
    ids: List[str] = []
    pri = plan.get("priority") if plan.get("priority") in (1, 2, 3, 4, 5) else t["priority"]
    lines = []
    for i, s in enumerate(clean):
        sub = create_task(s["title"], s.get("objective", ""), creator="orchestrator", department=s["department"],
                          priority=pri, depends_on=[ids[j] for j in s["depends_on"]], parent_id=t["id"], root_id=t["id"],
                          project_id=t["project_id"], depth=1, expected=[str(x) for x in (s.get("deliverables") or [])][:6],
                          criteria=s.get("objective", ""))
        ids.append(sub["id"])
        send_message("orchestrator", sub["agent_id"] or s["department"], "DELEGATION",
                     f"{s['title']}\nObjetivo: {s.get('objective', '')}\nEntregables: {', '.join(sub['expected'])}",
                     task_id=sub["id"], project_id=t["project_id"], department=s["department"], subject=s["title"], priority=pri)
        lines.append(f"{i + 1}. {s['department']} → {s['title']} ({sub['id']})" + (f" · depende de {', '.join(ids[j] for j in s['depends_on'])}" if s["depends_on"] else ""))
    plan_txt = "Plan del orquestador:\n" + "\n".join(lines)
    _set(t["id"], summary=plan_txt)
    set_status(t["id"], "WAITING", f"{len(ids)} subtareas delegadas")
    db.execute("UPDATE chat SET pending=0 WHERE task_id=?", (t["id"],))
    if t.get("chat_channel"):
        post_chat(t["chat_channel"], "orchestrator", f"He creado el proyecto {t['id']} y lo he repartido:\n{plan_txt}", task_id=t["id"])


async def _report(t: Dict[str, Any]) -> None:
    ceo = agents.get("ceo")
    _set(t["id"], agent_id="ceo")
    set_status(t["id"], "IN_PROGRESS", "La CEO consolida el informe final", attempts=t["attempts"] + 1)
    agents.set_status("ceo", "WORKING", f"Informe final de {t['id']}")
    subs = db.query("SELECT id,title,department,summary,deliverable FROM tasks WHERE parent_id=? AND status='COMPLETED' ORDER BY created_at", (t["id"],))
    parts = "\n\n".join(f"### {s['id']} · {s['department']} · {s['title']}\n{(s['deliverable'] or '')[:3500]}" for s in subs)
    prompt = (f"Proyecto {t['id']}: {t['title']}\nPetición: {t['description']}\n\nEntregables verificados de los departamentos:\n{parts}\n\n"
              "Redacta el INFORME FINAL para el propietario en Markdown: resumen ejecutivo, resultados por departamento, "
              "plan de acción con próximos pasos, decisiones que necesita tomar él. Responde SOLO JSON: "
              '{"deliverable": "markdown", "summary": "2 frases"}')
    out = await asyncio.wait_for(llm.chat_json(yield_to_calls_=True, messages=[{"role": "system", "content": agents.system_prompt(ceo)},
                                                {"role": "user", "content": prompt}], model=ceo["model"]),
                                 timeout=float(ceo["timeout_s"]))
    deliverable = out.get("deliverable") or ""
    if len(deliverable) < 80:
        deliverable = "# Informe final\n\n" + "\n\n".join(f"## {s['department']}: {s['title']}\n{s['summary'] or ''}" for s in subs)
    _set(t["id"], deliverable=deliverable, summary=(out.get("summary") or "")[:500], model_calls=t["model_calls"] + 1)
    _complete(get_task(t["id"]))


# ======================= Ejecución de un agente =======================
def _context_for(t: Dict[str, Any], a: Dict[str, Any]) -> (str, List[str]):
    parts: List[str] = []
    for dep_id in t["depends_on"]:
        d = get_task(dep_id)
        if d and d["deliverable"]:
            parts.append(f"## Resultado recibido de {d['department']} ({d['id']} · {d['title']})\n{d['deliverable'][:4000]}")
    for ch in db.query("SELECT * FROM tasks WHERE parent_id=? AND status='COMPLETED'", (t["id"],)):
        parts.append(f"## Respuesta de {ch['department']} a tu petición ({ch['id']})\n{(ch['deliverable'] or '')[:4000]}")
    docs = knowledge.search(f"{t['title']} {t['description']}", department=a["department"], limit=3) if agents.can_use(a, "buscar_conocimiento") else []
    sources = []
    if docs:
        parts.append("## Documentos de la empresa relevantes")
        for d in docs:
            parts.append(f"[Fuente: {d['title']}]\n{d['text'][:1200]}")
            if d["title"] not in sources:
                sources.append(d["title"])
    mem = knowledge.memories_for_agent(a, t["project_id"])
    if mem:
        parts.append("## Memoria relevante\n" + "\n".join(f"- ({m['scope']}) {m['content']}" for m in mem))
    rev = t["review"] if isinstance(t["review"], dict) else None
    if rev and not rev.get("approved", True):
        parts.append(f"## Revisión anterior (corrige esto)\n{rev.get('feedback', '')}\nFalta: {', '.join(rev.get('missing') or [])}")
    if t["status"] == "PENDING" and db.scalar("SELECT COUNT(*) FROM task_logs WHERE task_id=? AND text LIKE '%límite de delegación%'", (t["id"],)):
        parts.append("## Nota\nNo puedes pedir más ayuda: completa el trabajo con la información disponible.")
    return "\n\n".join(parts), sources


async def _execute(t: Dict[str, Any], a: Dict[str, Any]) -> None:
    set_status(t["id"], "IN_PROGRESS", f"{a['name']} empieza a trabajar", started_at=t["started_at"] or now(),
               attempts=t["attempts"] + 1)
    agents.set_status(a["id"], "THINKING", f"Analizando {t['id']}: {t['title']}")
    ctx, sources = _context_for(t, a)
    user = (f"TAREA {t['id']}: {t['title']}\nDescripción: {t['description'] or '(sin descripción)'}\n"
            f"Entregables esperados: {', '.join(t['expected']) or 'un entregable completo y útil'}\n"
            f"Criterios de aceptación: {t['criteria'] or 'completo, concreto, sin datos inventados'}\n\n{ctx}\n\n{agents.WORK_FORMAT}")
    agents.set_status(a["id"], "WORKING", f"Trabajando en {t['id']}: {t['title']}")
    out = await asyncio.wait_for(llm.chat_json(yield_to_calls_=True, messages=[{"role": "system", "content": agents.system_prompt(a)},
                                                {"role": "user", "content": user}], model=a["model"], temperature=a["temperature"]),
                                 timeout=float(a["timeout_s"]))
    calls = t["model_calls"] + 1
    _set(t["id"], model_calls=calls)
    status = str(out.get("status", "done")).lower()

    # --- Petición de ayuda a otro departamento (delegación real) ---
    help_req = out.get("help_request") if isinstance(out.get("help_request"), dict) else None
    if status == "need_help" and help_req:
        code = agents.resolve_department(str(help_req.get("department", ""))) or str(help_req.get("department", "")).upper()
        request = str(help_req.get("request", "")).strip()
        ok = (code and agents.department(code) and code != a["department"] and request
              and t["depth"] < min(a["max_depth"], db.setting_int("max_delegation_depth"))
              and agents.can_use(a, "pedir_ayuda_departamento"))
        if ok:
            try:
                agents.set_status(a["id"], "COMMUNICATING", f"Pidiendo ayuda a {code}")
                child = create_task(f"Ayuda para {t['id']}: {request[:120]}", request, creator=a["id"], department=code,
                                    priority=max(1, t["priority"] - 1), parent_id=t["id"], root_id=t["root_id"],
                                    project_id=t["project_id"], depth=t["depth"] + 1, expected=["Respuesta a la petición"],
                                    criteria="Responde concretamente a lo solicitado")
                send_message(a["id"], child["agent_id"] or code, "REQUEST", request, task_id=child["id"],
                             project_id=t["project_id"], department=code, subject=f"Petición de {a['department']}")
                set_status(t["id"], "WAITING", f"Esperando respuesta de {code} ({child['id']})")
                return
            except RuntimeError as e:
                log(t["id"], f"Delegación rechazada ({e}); límite de delegación: continúa con lo disponible", "warning")
        else:
            log(t["id"], "Petición de ayuda no permitida (límite de delegación o departamento no válido)", "warning")
        if t["attempts"] + 1 > db.setting_int("max_retries") + 1:
            set_status(t["id"], "FAILED", "Insiste en pedir ayuda que no se puede conceder", failure="Delegación no permitida")
            _escalate(get_task(t["id"]), "El agente no puede avanzar sin ayuda de otro departamento")
            return
        set_status(t["id"], "PENDING", "límite de delegación: debe completar con la información disponible")
        return

    deliverable = str(out.get("deliverable") or "").strip()
    used = [s for s in (out.get("sources") or []) if isinstance(s, str)]
    srcs = list(dict.fromkeys([s for s in sources if any(s.lower() in u.lower() or u.lower() in s.lower() for u in used)] or (sources if used else [])))
    if srcs and "Fuentes" not in deliverable:
        deliverable += "\n\n---\n**Fuentes:** " + "; ".join(srcs)
    _set(t["id"], deliverable=deliverable, summary=str(out.get("summary") or "")[:500], sources=db.jdump(srcs))

    # --- Verificación real del entregable ---
    agents.set_status(a["id"], "REVIEWING", f"Verificando {t['id']}")
    set_status(t["id"], "REVIEW", "Entregable recibido; en revisión")
    verdict = await verify(get_task(t["id"]), a)
    _set(t["id"], review=db.jdump(verdict), model_calls=calls + (1 if verdict.get("llm") else 0))
    if not verdict["approved"]:
        if t["attempts"] + 1 <= db.setting_int("max_retries"):
            set_status(t["id"], "PENDING", "La revisión pide correcciones: " + verdict.get("feedback", "")[:200])
        else:
            set_status(t["id"], "FAILED", "No supera la verificación tras los reintentos", failure=verdict.get("feedback", ""))
            _escalate(get_task(t["id"]), "No supera la verificación: " + verdict.get("feedback", "")[:200])
        return

    mem = out.get("memory")
    if isinstance(mem, str) and len(mem.strip()) > 15 and agents.can_use(a, "guardar_memoria"):
        try:
            knowledge.add_memory("agent", a["id"], mem.strip(), source=a["id"], ttl_days=180)
            if t["project_id"]:
                knowledge.add_memory("project", t["project_id"], mem.strip(), source=a["id"])
        except ValueError:
            pass

    action = out.get("sensitive_action")
    if status == "needs_approval" or (isinstance(action, str) and action in agents.SENSITIVE):
        action = action if isinstance(action, str) and action else "acción externa"
        perm = agents.check_tool(a, action) if action in agents.TOOLS else "approval"
        if perm == "deny":
            log(t["id"], f"Acción «{action}» bloqueada: el agente no tiene ese permiso", "warning")
            events.emit("security.blocked", agent=a["id"], task_id=t["id"], details=f"{a['id']} intentó {action}", outcome="blocked")
        _set(t["id"], approval_status="PENDING", approval_action=action)
        set_status(t["id"], "APPROVAL_REQUIRED", f"Requiere tu aprobación para: {action}")
        send_message(a["id"], "owner", "APPROVAL_REQUEST", f"Necesito tu aprobación para «{action}» en {t['id']}: {t['title']}",
                     task_id=t["id"], department=a["department"], subject="Aprobación necesaria", priority=1)
        return
    _complete(get_task(t["id"]))


async def verify(t: Dict[str, Any], a: Dict[str, Any]) -> Dict[str, Any]:
    d = (t["deliverable"] or "").strip()
    if len(d) < 120:
        return {"approved": False, "feedback": "El entregable está vacío o es demasiado corto.", "missing": t["expected"], "llm": False}
    if re.search(r"como (un )?modelo de lenguaje|as an ai language model", d, re.I):
        return {"approved": False, "feedback": "El entregable contiene evasivas en lugar de trabajo.", "missing": [], "llm": False}
    reviewer = agents.get(agents.department(a["department"])["manager_id"] or "ceo")
    if not reviewer or reviewer["id"] == a["id"]:
        reviewer = agents.get("ceo")
    prompt = (f"Revisa el entregable de la tarea {t['id']} «{t['title']}».\nEntregables esperados: {t['expected'] or ['entregable completo']}\n"
              f"Criterios: {t['criteria'] or 'completo y concreto'}\n\nENTREGABLE:\n{d[:6000]}\n\n"
              "¿Cumple los entregables y criterios? Sé exigente pero justo. Responde SOLO JSON: "
              '{"approved": true|false, "missing": [string], "feedback": "string breve"}')
    out = await asyncio.wait_for(llm.chat_json(yield_to_calls_=True, messages=[{"role": "system", "content": f"Eres {reviewer['name']}, {reviewer['position']}, revisor de calidad."},
                                                {"role": "user", "content": prompt}], model=reviewer["model"], temperature=0.1),
                                 timeout=float(reviewer["timeout_s"]))
    approved = out.get("approved")
    if isinstance(approved, str):
        approved = approved.lower() in ("true", "si", "sí", "yes")
    return {"approved": bool(approved) if approved is not None else True, "missing": out.get("missing") or [],
            "feedback": str(out.get("feedback") or ""), "reviewer": reviewer["id"], "llm": True}


def _complete(t: Dict[str, Any]) -> None:
    path = config.DELIVERABLES_DIR / f"{t['id']}.md"
    path.write_text(f"# {t['id']} · {t['title']}\n\n{t['deliverable'] or ''}\n", encoding="utf-8")
    set_status(t["id"], "COMPLETED", "Entregable verificado")
    db.execute("UPDATE chat SET pending=0 WHERE task_id=?", (t["id"],))
    agents.refresh_idle(t["agent_id"])
    # Notificar a quien lo necesita
    if t["parent_id"]:
        parent = get_task(t["parent_id"])
        if parent:
            try:
                send_message(t["agent_id"] or t["department"], parent["agent_id"] or "orchestrator",
                             "RESPONSE" if parent["kind"] == "WORK" else "RESULT",
                             (t["summary"] or t["deliverable"] or "")[:1500], task_id=t["id"], project_id=t["project_id"],
                             department=t["department"], subject=f"Resultado de {t['id']}", attachments=[str(path.name)])
            except RuntimeError:
                pass
            if parent["kind"] == "WORK" and parent["status"] == "WAITING":
                pending = db.scalar("SELECT COUNT(*) FROM tasks WHERE parent_id=? AND status NOT IN ('COMPLETED','FAILED','CANCELLED')", (parent["id"],))
                if not pending:
                    set_status(parent["id"], "PENDING", "Respuesta recibida; continúa el trabajo")
            elif parent["kind"] == "ROOT" and parent["status"] in ("WAITING", "BLOCKED"):
                left = db.scalar("SELECT COUNT(*) FROM tasks WHERE parent_id=? AND status NOT IN ('COMPLETED','CANCELLED')", (parent["id"],))
                if not left:
                    _set(parent["id"], kind="REPORT")
                    set_status(parent["id"], "PENDING", "Todas las subtareas verificadas; toca el informe final")
    for dep in db.query("SELECT id, agent_id, department FROM tasks WHERE depends_on LIKE ?", (f'%"{t["id"]}"%',)):
        try:
            send_message(t["agent_id"] or "", dep["agent_id"] or dep["department"], "RESULT",
                         f"Te paso el resultado de {t['id']} ({t['title']}) para tu tarea {dep['id']}.",
                         task_id=dep["id"], project_id=t["project_id"], department=dep["department"], subject=f"Resultado de {t['id']}")
        except RuntimeError:
            pass
    if t["kind"] in ("ROOT", "REPORT") and t["project_id"]:
        db.execute("UPDATE projects SET status='COMPLETED', updated_at=? WHERE id=?", (now(), t["project_id"]))
        events.emit("project.updated", task_id=t["id"], details={"project": t["project_id"], "status": "COMPLETED"})
    if t.get("chat_channel"):
        who = t["agent_id"] or "orchestrator"
        body = t["deliverable"] if t["kind"] in ("ROOT", "REPORT") and len(t["deliverable"] or "") < 1500 else (t["summary"] or (t["deliverable"] or "")[:600])
        post_chat(t["chat_channel"], who, f"✅ {t['id']} completada.\n\n{body}", task_id=t["id"])
    for hook in completion_hooks:
        try:
            hook(t)
        except Exception:  # noqa: BLE001
            pass
    kick()


# ======================= Parada de emergencia =======================
def emergency_stop(on: bool) -> Dict[str, Any]:
    db.set_setting("emergency_stop", "1" if on else "0")
    stopped = 0
    if on:
        for tid, job in list(_running.items()):
            job.cancel()
            stopped += 1
        db.execute("UPDATE calls SET status='ENDED', ended_at=? WHERE status='ACTIVE'", (now(),))
        for a in db.query("SELECT id FROM agents WHERE active=1"):
            agents.set_status(a["id"], "OFFLINE", "Parada de emergencia")
        events.emit("security.emergency_stop", actor="owner", details=f"{stopped} ejecuciones detenidas", outcome="stopped")
    else:
        db.execute("UPDATE agents SET status='IDLE', activity='Disponible' WHERE active=1 AND paused=0")
        events.emit("security.resumed", actor="owner", details="Oficina reanudada", outcome="ok")
        kick()
    return {"emergency_stop": on, "stopped": stopped}


def pause_agent(agent_id: str, paused: bool) -> None:
    db.execute("UPDATE agents SET paused=?, updated_at=? WHERE id=?", (1 if paused else 0, now(), agent_id))
    if paused:
        for tid in list(_running):
            if db.scalar("SELECT agent_id FROM tasks WHERE id=?", (tid,)) == agent_id:
                _running[tid].cancel()
    agents.refresh_idle(agent_id)
    events.emit("agent.paused" if paused else "agent.resumed", actor="owner", agent=agent_id)
    kick()


def pause_department(code: str, paused: bool) -> None:
    db.execute("UPDATE departments SET paused=? WHERE code=?", (1 if paused else 0, code))
    for a in agents.by_department(code):
        if paused:
            for tid in list(_running):
                if db.scalar("SELECT agent_id FROM tasks WHERE id=?", (tid,)) == a["id"]:
                    _running[tid].cancel()
            agents.set_status(a["id"], "OFFLINE", "Departamento en pausa")
        else:
            agents.refresh_idle(a["id"])
    events.emit("department.paused" if paused else "department.resumed", actor="owner", department=code)
    kick()


def running_ids() -> List[str]:
    return list(_running)


# ======================= Chat interno =======================
def post_chat(channel: str, author: str, content: str, task_id: Optional[str] = None, pending: bool = False) -> int:
    cur = db.execute("INSERT INTO chat(channel,author,content,ts,task_id,pending) VALUES(?,?,?,?,?,?)",
                     (channel, author, content, now(), task_id, 1 if pending else 0))
    events.emit("chat.message", actor=author, task_id=task_id,
                data={"channel": channel, "id": cur.lastrowid, "author": author, "content": content[:4000], "pending": pending})
    return cur.lastrowid


MENTION = re.compile(r"@([\wáéíóúñÁÉÍÓÚÑ]+)")


async def handle_owner_chat(channel: str, text: str) -> Dict[str, Any]:
    text = text.strip()
    if not text:
        raise ValueError("Mensaje vacío")
    post_chat(channel, "owner", text)
    if channel.startswith("agent:"):
        aid = channel.split(":", 1)[1]
        a = agents.get(aid)
        if not a:
            raise KeyError("Agente no encontrado")
        asyncio.create_task(_direct_reply(channel, a))
        return {"mode": "direct", "agent": aid}
    m = MENTION.search(text)
    target = m.group(1) if m else ("CEO" if channel in ("company", "ceo") else channel.split(":", 1)[-1])
    clean = MENTION.sub("", text).strip() or text
    code = agents.resolve_department(target)
    if target.lower() in ("ceo", "orquestador", "orchestrator", "direccion", "dirección", "todos", "empresa") or code == "EXECUTIVE" or not code:
        t = create_task(clean[:120], clean, creator="owner", kind="ROOT", chat_channel=channel)
        post_chat(channel, "orchestrator", f"Recibido. Lo analizo como {t['id']}…", task_id=t["id"], pending=True)
        return {"mode": "orchestrator", "task_id": t["id"]}
    t = create_task(clean[:120], clean, creator="owner", department=code, chat_channel=channel)
    if t["agent_id"]:
        post_chat(channel, t["agent_id"], f"Recibido. Me pongo con ello ({t['id']}).", task_id=t["id"], pending=True)
    return {"mode": "department", "task_id": t["id"], "department": code}


async def _direct_reply(channel: str, a: Dict[str, Any]) -> None:
    if db.setting_int("emergency_stop"):
        post_chat(channel, "system", "Parada de emergencia activa: los agentes no responden.")
        return
    if not agents.available(a):
        post_chat(channel, "system", f"{a['name']} está en pausa o desactivado.")
        return
    hist = db.query("SELECT author, content FROM chat WHERE channel=? AND pending=0 ORDER BY id DESC LIMIT 12", (channel,))[::-1]
    msgs = [{"role": "system", "content": agents.system_prompt(a) + "\nConversación directa con el propietario: responde de forma natural y útil, sin JSON."}]
    for h in hist:
        msgs.append({"role": "user" if h["author"] == "owner" else "assistant", "content": h["content"]})
    agents.set_status(a["id"], "COMMUNICATING", "Conversando con el propietario")
    try:
        reply = await llm.chat(msgs, yield_to_calls_=True, model=a["model"], temperature=a["temperature"], timeout=float(a["timeout_s"]))
        post_chat(channel, a["id"], reply.strip() or "(sin respuesta)")
    except llm.LLMUnavailable as e:
        post_chat(channel, "system", f"⚠️ {e}")
    except Exception as e:  # noqa: BLE001
        post_chat(channel, "system", f"⚠️ Error: {e}")
    finally:
        agents.refresh_idle(a["id"])
