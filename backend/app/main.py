"""API central de ISLAND CREW AI OFFICE (FastAPI + WebSocket)."""
import asyncio
import os
import secrets
import shutil
import subprocess
import sys
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import (agents, audiosocket, automations, career, config, crm, db, engine, events, knowledge, llm, org_data, pbx, phone, system,
               telephony_tests, voice, voicecenter)

TOKEN_FILE = config.DATA_DIR / "owner.token"
FRONTEND = config.ROOT / "frontend"


def owner_token() -> str:
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text(secrets.token_urlsafe(32))
        os.chmod(TOKEN_FILE, 0o600)
    return TOKEN_FILE.read_text().strip()


_bg: List[asyncio.Task] = []


async def _metrics_loop() -> None:
    while True:
        await asyncio.sleep(5)
        if events.client_count():
            events.emit("system.metrics", data=system.metrics())


async def _warm_voice_model() -> None:
    """Deja el modelo de conversación ya cargado en memoria al arrancar: la primera llamada responde sin esperar."""
    try:
        a = next((agents.get(e["agent_id"]) for e in phone.extensions() if e["department"] == "RECEPTION"), None) or agents.get("reception")
        def _warm_audio() -> None:  # reconocimiento y voz ya cargados: el primer turno de la primera llamada tardaba 6-11 s
            try:
                voice.transcribe_pcm(b"\x00\x00" * 8000, None)
                voice._whisper_model()  # motor de respaldo ya cargado: si la GPU devuelve vacío, el primer turno no espera 4 s a cargarlo
                if voice.tts_available():
                    voice.synth_pcm("Hola, gracias por llamar a Island Crew.", "es", phone.voice_spec(a))
            except Exception:  # noqa: BLE001
                pass
        asyncio.get_running_loop().run_in_executor(None, _warm_audio)
        phone.prewarm(a, "SIP")  # mismo prefijo que verá la primera llamada (lo que Ollama ya leyó no se vuelve a leer)

        async def _keep_hot() -> None:  # si un trabajo de fondo borró lo leído, se vuelve a leer en reposo (nunca durante una llamada)
            while True:
                await asyncio.sleep(40)
                try:
                    if not phone._voice_call_active():
                        phone.prewarm(a, "SIP")
                except Exception:  # noqa: BLE001
                    pass
        asyncio.get_running_loop().create_task(_keep_hot())
    except Exception:  # noqa: BLE001
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.connect()
    agents.seed()
    automations.seed()
    recovered = engine.recover_on_start()
    events.bind_loop(asyncio.get_running_loop())
    events.listeners.append(automations.on_event)
    if automations.completion_hook not in engine.completion_hooks:
        engine.completion_hooks.append(automations.completion_hook)
    knowledge.purge_expired()
    pbx.seed_accounts()
    voicecenter.sync()
    owner_token()
    events.emit("system.started", details=f"v{config.VERSION} · {recovered} tareas recuperadas", outcome="ok")
    if os.environ.get("ICO_NO_WORKERS") != "1":
        _bg.append(asyncio.create_task(engine.worker_loop()))
        _bg.append(asyncio.create_task(automations.loop()))
        from . import notify as _n
        _bg.append(asyncio.create_task(_n.loop()))
        _bg.append(asyncio.create_task(_metrics_loop()))
        _bg.append(asyncio.create_task(_warm_voice_model()))
    if os.environ.get("ICO_NO_AUDIOSOCKET") != "1":
        try:
            await audiosocket.start_server()
        except OSError as e:
            events.emit("system.alert", details=f"No se pudo abrir el puerto de audio de la centralita: {e}", outcome="error")
    if os.environ.get("ICO_NO_WORKERS") != "1" and db.setting_int("pbx_autostart") and all(pbx.installed().values()):
        async def _auto():
            try:
                await pbx.start(owner_token())
            except Exception as e:  # noqa: BLE001
                events.emit("pbx.error", details=f"La centralita no arrancó sola: {e}", outcome="error")
        _bg.append(asyncio.create_task(_auto()))
    if os.environ.get("ICO_NO_WORKERS") != "1" and voice.mic_available():
        async def _mics():
            """Detecta al momento el micrófono del iPhone (o cualquier otro) cuando macOS lo conecta o lo pierde."""
            while True:
                try:
                    ch = await asyncio.to_thread(voice.watch_mics)
                    if ch:
                        txt = ("Micrófono conectado: " + ", ".join(ch["added"])) if ch["added"] else ("Micrófono desconectado: " + ", ".join(ch["removed"]))
                        events.emit("voice.mics_changed", details=txt, outcome="ok" if ch["added"] else "warning")
                except Exception:  # noqa: BLE001
                    pass
                await asyncio.sleep(5)
        _bg.append(asyncio.create_task(_mics()))
    yield
    await audiosocket.stop_server()
    for t in _bg:
        t.cancel()
    _bg.clear()
    events.emit("system.stopped", details="Apagado ordenado", outcome="ok")


app = FastAPI(title="ISLAND CREW AI OFFICE", version=config.VERSION, lifespan=lifespan)

# ---------------- Seguridad: autenticación + límite de peticiones ----------------
_hits: Dict[str, deque] = defaultdict(deque)


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path != "/api/health":
        tok = request.headers.get("x-owner-token") or request.query_params.get("t")
        if not tok or not secrets.compare_digest(tok, owner_token()):
            events.emit("security.denied", actor=request.client.host if request.client else "?", details=f"{request.method} {path}", outcome="blocked")
            return JSONResponse({"detail": "No autorizado"}, status_code=401)
        q = _hits["owner"]
        now = time.time()
        while q and now - q[0] > 60:
            q.popleft()
        limit = db.setting_int("rate_limit_per_min") * 5  # la interfaz hace varias lecturas por pantalla
        if len(q) >= limit:
            return JSONResponse({"detail": "Demasiadas peticiones; espera un momento"}, status_code=429)
        q.append(now)
    return await call_next(request)


def err(e: Exception) -> HTTPException:
    if isinstance(e, KeyError):
        return HTTPException(404, str(e).strip("'"))
    if isinstance(e, PermissionError):
        return HTTPException(403, str(e))
    if isinstance(e, (ValueError, RuntimeError, FileNotFoundError)):
        return HTTPException(400, str(e))
    return HTTPException(500, str(e))


def agent_out(a: Dict[str, Any]) -> Dict[str, Any]:
    a = dict(a)
    for k in ("tools", "permissions", "memory_access", "transfer_targets"):
        a[k] = db.jload(a.get(k), [] if k != "permissions" else {})
    a["model_effective"] = a["model"] or llm.current_model()
    a["queue"] = db.scalar("SELECT COUNT(*) FROM tasks WHERE agent_id=? AND status IN ('PENDING','ASSIGNED','WAITING','IN_PROGRESS','REVIEW')", (a["id"],))
    return a


# ---------------- Estado general ----------------
@app.get("/api/health")
async def health():
    st = await llm.status()
    return {"ok": True, "version": config.VERSION, "db": config.DB_PATH.exists(), "ollama": st["online"],
            "models": [m["name"] for m in st["models"]], "emergency_stop": bool(db.setting_int("emergency_stop")),
            "workers": len(engine.running_ids())}


@app.get("/api/bootstrap")
async def bootstrap():
    return {"version": config.VERSION, "company": org_data.COMPANY, "departments": agents.departments(),
            "agents": [agent_out(a) for a in db.query("SELECT * FROM agents ORDER BY department, is_manager DESC, name")],
            "tools": agents.TOOLS, "settings": {k: db.get_setting(k) for k in config.DEFAULTS}}


@app.get("/api/dashboard")
async def dashboard():
    counts = {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) n FROM tasks GROUP BY status")}
    ag = {r["status"]: r["n"] for r in db.query("SELECT status, COUNT(*) n FROM agents WHERE active=1 GROUP BY status")}
    st = await llm.status()
    alerts = db.query("SELECT * FROM events WHERE type IN ('system.alert','agent.error','security.denied','security.blocked') ORDER BY id DESC LIMIT 8")
    return {"tasks": counts, "agents": ag, "agents_total": db.scalar("SELECT COUNT(*) FROM agents"),
            "agents_active": db.scalar("SELECT COUNT(*) FROM agents WHERE active=1 AND paused=0"),
            "calls_active": db.scalar("SELECT COUNT(*) FROM calls WHERE status='ACTIVE'"),
            "calls_today": db.scalar("SELECT COUNT(*) FROM calls WHERE started_at>?", (time.time() - 86400,)),
            "projects_active": db.scalar("SELECT COUNT(*) FROM projects WHERE status='ACTIVE'"),
            "approvals": db.scalar("SELECT COUNT(*) FROM tasks WHERE status='APPROVAL_REQUIRED'"),
            "llm": {"online": st["online"], "model": llm.current_model(), "running": st["running"],
                    "installed": any(m["name"] == llm.current_model() for m in st["models"])},
            "running": engine.running_ids(), "metrics": system.metrics(),
            "recent": db.query("SELECT * FROM events ORDER BY id DESC LIMIT 25"), "alerts": alerts,
            "emergency_stop": bool(db.setting_int("emergency_stop"))}


# ---------------- Agentes ----------------
class AgentIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    department: str
    position: str = Field(min_length=2, max_length=80)
    role: str = Field(min_length=5, max_length=1000)
    instructions: str = ""
    personality: str = ""
    style: str = ""
    language: str = "es"
    model: Optional[str] = None
    temperature: float = Field(0.4, ge=0, le=1.5)
    voice: str = ""
    voice_rate: int = Field(0, ge=0, le=320)
    call_prompt: str = Field("", max_length=2500)
    transfer_targets: List[str] = []
    tools: List[str] = []
    memory_access: List[str] = ["company", "department", "agent", "project"]
    manager_id: Optional[str] = None
    autonomy: int = Field(2, ge=1, le=5)
    max_concurrent: int = Field(1, ge=1, le=4)
    max_depth: int = Field(2, ge=0, le=3)
    timeout_s: int = Field(240, ge=30, le=900)


def _validate_agent(body: AgentIn) -> None:
    if not agents.department(body.department):
        raise HTTPException(400, "Departamento desconocido")
    bad = [t for t in body.tools if t not in agents.TOOLS or agents.TOOLS[t]["level"] >= 5]
    if bad:
        events.emit("security.blocked", actor="owner", details=f"Herramientas prohibidas para agentes: {bad}", outcome="blocked")
        raise HTTPException(403, f"Herramientas no asignables (reservadas al propietario): {', '.join(bad)}")
    if any(not agents.department(t) for t in body.transfer_targets):
        raise HTTPException(400, "Destino de transferencia desconocido")
    bad_mem = [m for m in body.memory_access if m not in knowledge.SCOPES]
    if bad_mem:
        raise HTTPException(400, "Ámbito de memoria no válido")


@app.get("/api/agents")
async def list_agents():
    return [agent_out(a) for a in db.query("SELECT * FROM agents ORDER BY department, is_manager DESC, name")]


@app.get("/api/agents/{aid}")
async def agent_detail(aid: str):
    a = agents.get(aid)
    if not a:
        raise HTTPException(404, "Agente no encontrado")
    return {**agent_out(a),
            "tasks": db.query("SELECT id,title,status,priority,updated_at,kind FROM tasks WHERE agent_id=? ORDER BY updated_at DESC LIMIT 40", (aid,)),
            "events": db.query("SELECT * FROM events WHERE agent=? ORDER BY id DESC LIMIT 40", (aid,)),
            "messages": db.query("SELECT * FROM messages WHERE sender=? OR recipient=? ORDER BY ts DESC LIMIT 40", (aid, aid)),
            "memories": db.query("SELECT * FROM memories WHERE scope='agent' AND scope_ref=? ORDER BY updated_at DESC", (aid,)),
            "stats": db.one("SELECT COUNT(*) total, SUM(status='COMPLETED') completed, SUM(status='FAILED') failed, "
                            "AVG(CASE WHEN status='COMPLETED' THEN finished_at-started_at END) avg_s, SUM(model_calls) model_calls "
                            "FROM tasks WHERE agent_id=?", (aid,))}


@app.post("/api/agents")
async def create_agent(body: AgentIn):
    _validate_agent(body)
    base = "".join(c for c in body.name.lower() if c.isalnum()) or "agente"
    aid = base
    i = 2
    while agents.get(aid):
        aid, i = f"{base}{i}", i + 1
    now = time.time()
    perms = {"read": ["company_knowledge", f"{body.department.lower()}_data"], "write": ["drafts", "tasks"], "restricted": org_data.RESTRICTED}
    db.execute("INSERT INTO agents(id,name,department,position,role,instructions,personality,style,language,model,temperature,voice,tools,"
               "permissions,memory_access,manager_id,autonomy,max_concurrent,max_depth,timeout_s,created_at,updated_at,voice_rate,call_prompt,transfer_targets) "
               "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (aid, body.name, body.department, body.position, body.role, body.instructions, body.personality, body.style, body.language,
                body.model, body.temperature, body.voice, db.jdump(body.tools or org_data.DEFAULT_TOOLS), db.jdump(perms),
                db.jdump(body.memory_access), body.manager_id or (agents.department(body.department) or {}).get("manager_id"),
                body.autonomy, body.max_concurrent, body.max_depth, body.timeout_s, now, now, body.voice_rate, body.call_prompt,
                db.jdump(body.transfer_targets)))
    events.emit("agent.created", actor="owner", agent=aid, department=body.department, details=body.position)
    return agent_out(agents.get(aid))


@app.put("/api/agents/{aid}")
async def update_agent(aid: str, body: AgentIn):
    if not agents.get(aid):
        raise HTTPException(404, "Agente no encontrado")
    _validate_agent(body)
    db.execute("UPDATE agents SET name=?,department=?,position=?,role=?,instructions=?,personality=?,style=?,language=?,model=?,temperature=?,"
               "voice=?,tools=?,memory_access=?,manager_id=?,autonomy=?,max_concurrent=?,max_depth=?,timeout_s=?,voice_rate=?,call_prompt=?,transfer_targets=?,"
               "config_version=config_version+1,updated_at=? WHERE id=?",
               (body.name, body.department, body.position, body.role, body.instructions, body.personality, body.style, body.language,
                body.model or None, body.temperature, body.voice, db.jdump(body.tools), db.jdump(body.memory_access), body.manager_id,
                body.autonomy, body.max_concurrent, body.max_depth, body.timeout_s, body.voice_rate, body.call_prompt,
                db.jdump(body.transfer_targets), time.time(), aid))
    events.emit("agent.config_changed", actor="owner", agent=aid, department=body.department, details="Configuración actualizada")
    return agent_out(agents.get(aid))


@app.post("/api/agents/{aid}/clone")
async def clone_agent(aid: str):
    a = agents.get(aid)
    if not a:
        raise HTTPException(404, "Agente no encontrado")
    body = AgentIn(name=f"{a['name']} (copia)", department=a["department"], position=a["position"], role=a["role"],
                   instructions=a["instructions"], personality=a["personality"] or "", style=a["style"] or "", language=a["language"],
                   model=a["model"], temperature=a["temperature"], voice=a["voice"] or "", tools=db.jload(a["tools"], []),
                   memory_access=db.jload(a["memory_access"], []), manager_id=a["manager_id"], autonomy=a["autonomy"],
                   max_concurrent=a["max_concurrent"], max_depth=a["max_depth"], timeout_s=a["timeout_s"],
                   voice_rate=a.get("voice_rate") or 0, call_prompt=a.get("call_prompt") or "",
                   transfer_targets=db.jload(a.get("transfer_targets"), []) or [])
    return await create_agent(body)


@app.delete("/api/agents/{aid}")
async def delete_agent(aid: str, confirm: str = ""):
    if confirm != "BORRAR":
        raise HTTPException(400, "Confirma escribiendo BORRAR")
    if aid in ("ceo", "orchestrator", "reception"):
        raise HTTPException(403, "Este agente es esencial para la oficina y no se puede borrar (puedes pausarlo)")
    if db.scalar("SELECT COUNT(*) FROM departments WHERE manager_id=?", (aid,)):
        raise HTTPException(400, "Es jefe de departamento: asigna otro jefe antes de borrarlo")
    for t in db.query("SELECT id FROM tasks WHERE agent_id=? AND status NOT IN ('COMPLETED','FAILED','CANCELLED')", (aid,)):
        engine.cancel(t["id"])
    db.execute("DELETE FROM agents WHERE id=?", (aid,))
    events.emit("agent.deleted", actor="owner", agent=aid, outcome="ok")
    return {"deleted": aid}


@app.post("/api/agents/{aid}/{action}")
async def agent_action(aid: str, action: str):
    a = agents.get(aid)
    if not a:
        raise HTTPException(404, "Agente no encontrado")
    if action in ("pause", "resume"):
        engine.pause_agent(aid, action == "pause")
    elif action in ("activate", "deactivate"):
        db.execute("UPDATE agents SET active=? WHERE id=?", (1 if action == "activate" else 0, aid))
        if action == "deactivate":
            engine.pause_agent(aid, True)
            db.execute("UPDATE agents SET paused=0 WHERE id=?", (aid,))
        agents.refresh_idle(aid)
        events.emit(f"agent.{action}d", actor="owner", agent=aid)
        engine.kick()
    elif action == "stop":
        for t in db.query("SELECT id FROM tasks WHERE agent_id=? AND status IN ('IN_PROGRESS','REVIEW')", (aid,)):
            engine.cancel(t["id"])
    else:
        raise HTTPException(400, "Acción no válida")
    return agent_out(agents.get(aid))


# ---------------- Departamentos ----------------
@app.get("/api/departments")
async def list_departments():
    out = []
    for d in agents.departments():
        s = db.one("SELECT COUNT(*) total, SUM(status='COMPLETED') completed, SUM(status='FAILED') failed, "
                   "SUM(status NOT IN ('COMPLETED','FAILED','CANCELLED')) open FROM tasks WHERE department=?", (d["code"],))
        ags = agents.by_department(d["code"])
        out.append({**d, "stats": s, "agents": len(ags),
                    "working": sum(1 for a in ags if a["status"] in ("THINKING", "WORKING", "REVIEWING", "COMMUNICATING", "ON_CALL")),
                    "manager": (agents.get(d["manager_id"]) or {}).get("name") if d["manager_id"] else None,
                    "activity": [a["activity"] for a in ags if a["status"] not in ("IDLE", "OFFLINE")][:3]})
    return out


@app.get("/api/departments/{code}")
async def department_detail(code: str):
    d = agents.department(code)
    if not d:
        raise HTTPException(404, "Departamento no encontrado")
    return {**d, "agents": [agent_out(a) for a in agents.by_department(code)],
            "tasks": db.query("SELECT id,title,status,priority,agent_id,updated_at FROM tasks WHERE department=? ORDER BY updated_at DESC LIMIT 50", (code,)),
            "inbox": db.query("SELECT * FROM messages WHERE department=? ORDER BY ts DESC LIMIT 40", (code,)),
            "events": db.query("SELECT * FROM events WHERE department=? ORDER BY id DESC LIMIT 30", (code,))}


class DeptIn(BaseModel):
    manager_id: Optional[str] = None
    description: Optional[str] = None


@app.put("/api/departments/{code}")
async def update_department(code: str, body: DeptIn):
    if not agents.department(code):
        raise HTTPException(404, "Departamento no encontrado")
    if body.manager_id:
        a = agents.get(body.manager_id)
        if not a or a["department"] != code:
            raise HTTPException(400, "El jefe debe pertenecer al departamento")
        db.execute("UPDATE agents SET is_manager=0 WHERE department=?", (code,))
        db.execute("UPDATE agents SET is_manager=1 WHERE id=?", (body.manager_id,))
        db.execute("UPDATE departments SET manager_id=? WHERE code=?", (body.manager_id, code))
    if body.description is not None:
        db.execute("UPDATE departments SET description=? WHERE code=?", (body.description, code))
    events.emit("department.updated", actor="owner", department=code)
    return agents.department(code)


@app.post("/api/departments/{code}/{action}")
async def department_action(code: str, action: str):
    if not agents.department(code) or action not in ("pause", "resume"):
        raise HTTPException(400, "Departamento o acción no válidos")
    engine.pause_department(code, action == "pause")
    return agents.department(code)


# ---------------- Tareas ----------------
class TaskIn(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field("", max_length=8000)
    department: Optional[str] = None
    agent_id: Optional[str] = None
    priority: int = Field(3, ge=1, le=5)
    expected: List[str] = []
    criteria: str = ""
    depends_on: List[str] = []
    project_id: Optional[str] = None
    due_at: Optional[float] = None


@app.get("/api/tasks")
async def list_tasks(status: str = "", department: str = "", q: str = "", project: str = "", agent: str = "", limit: int = 300):
    sql, p = "SELECT id,title,status,priority,department,agent_id,kind,parent_id,root_id,project_id,created_at,updated_at,summary,approval_action,depth FROM tasks WHERE 1=1", []
    if status:
        sts = status.split(",")
        sql += f" AND status IN ({','.join('?' * len(sts))})"
        p += sts
    if department:
        sql += " AND department=?"
        p.append(department)
    if agent:
        sql += " AND agent_id=?"
        p.append(agent)
    if project:
        sql += " AND project_id=?"
        p.append(project)
    if q:
        sql += " AND (title LIKE ? OR description LIKE ? OR id LIKE ?)"
        p += [f"%{q}%"] * 3
    return db.query(sql + " ORDER BY updated_at DESC LIMIT ?", p + [min(limit, 1000)])


@app.get("/api/tasks/{tid}")
async def task_detail(tid: str):
    t = engine.get_task(tid)
    if not t:
        raise HTTPException(404, "Tarea no encontrada")
    return {**t, "logs": db.query("SELECT * FROM task_logs WHERE task_id=? ORDER BY id", (tid,)),
            "messages": db.query("SELECT * FROM messages WHERE task_id=? OR task_id IN (SELECT id FROM tasks WHERE parent_id=?) ORDER BY ts", (tid, tid)),
            "children": db.query("SELECT id,title,status,department,agent_id,depends_on FROM tasks WHERE parent_id=? ORDER BY created_at", (tid,)),
            "running": tid in engine.running_ids()}


@app.get("/api/tasks/{tid}/deliverable")
async def task_deliverable(tid: str):
    p = config.DELIVERABLES_DIR / f"{tid}.md"
    if not p.exists():
        raise HTTPException(404, "Esta tarea aún no tiene entregable verificado")
    return FileResponse(str(p), filename=f"{tid}.md", media_type="text/markdown")


@app.post("/api/tasks")
async def create_task(body: TaskIn):
    try:
        if body.depends_on:
            for d in body.depends_on:
                if not engine.get_task(d):
                    raise ValueError(f"Dependencia inexistente: {d}")
        kind = "WORK" if (body.department or body.agent_id) else "ROOT"
        return engine.create_task(body.title, body.description, creator="owner", department=body.department, agent_id=body.agent_id,
                                  priority=body.priority, expected=body.expected, criteria=body.criteria, depends_on=body.depends_on,
                                  project_id=body.project_id, kind=kind, due_at=body.due_at)
    except Exception as e:  # noqa: BLE001
        raise err(e)


class ActionIn(BaseModel):
    agent_id: Optional[str] = None
    feedback: str = ""


@app.post("/api/tasks/{tid}/{action}")
async def task_action(tid: str, action: str, body: ActionIn = ActionIn()):
    try:
        if action == "cancel":
            engine.cancel(tid)
        elif action == "retry":
            engine.retry(tid)
        elif action == "reassign":
            engine.reassign(tid, body.agent_id or "")
        elif action == "approve":
            engine.decide_approval(tid, True, body.feedback)
        elif action == "reject":
            engine.decide_approval(tid, False, body.feedback)
        else:
            raise ValueError("Acción no válida")
        return engine.get_task(tid)
    except Exception as e:  # noqa: BLE001
        raise err(e)


# ---------------- Proyectos ----------------
class ProjectIn(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    objective: str = Field(min_length=10, max_length=6000)
    milestones: List[str] = []
    launch: bool = True


@app.get("/api/projects")
async def list_projects():
    out = []
    for p in db.query("SELECT * FROM projects ORDER BY updated_at DESC"):
        s = db.one("SELECT COUNT(*) total, SUM(status='COMPLETED') done FROM tasks WHERE project_id=? AND kind='WORK'", (p["id"],))
        p["milestones"] = db.jload(p["milestones"], [])
        p["progress"] = round((s["done"] or 0) / s["total"] * 100) if s["total"] else 0
        p["tasks_total"] = s["total"]
        out.append(p)
    return out


@app.post("/api/projects")
async def create_project(body: ProjectIn):
    pid = db.next_id("PRJ", 4)
    now = time.time()
    db.execute("INSERT INTO projects(id,name,objective,milestones,created_at,updated_at) VALUES(?,?,?,?,?,?)",
               (pid, body.name, body.objective, db.jdump(body.milestones), now, now))
    events.emit("project.created", actor="owner", details={"project": pid, "name": body.name})
    if body.launch:
        await launch_project(pid)
    return db.one("SELECT * FROM projects WHERE id=?", (pid,))


@app.post("/api/projects/{pid}/launch")
async def launch_project(pid: str):
    p = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    if not p:
        raise HTTPException(404, "Proyecto no encontrado")
    if p["root_task_id"]:
        rt = engine.get_task(p["root_task_id"])
        if rt and rt["status"] not in engine.TERMINAL:
            raise HTTPException(400, "El proyecto ya está en marcha")
    ms = db.jload(p["milestones"], [])
    t = engine.create_task(p["name"], p["objective"] + (f"\nHitos: {', '.join(ms)}" if ms else ""), creator="owner",
                           kind="ROOT", project_id=pid, chat_channel=f"project:{pid}")
    db.execute("UPDATE projects SET root_task_id=?, status='ACTIVE', updated_at=? WHERE id=?", (t["id"], time.time(), pid))
    events.emit("project.updated", actor="owner", task_id=t["id"], details={"project": pid, "status": "LAUNCHED"})
    return t


@app.get("/api/projects/{pid}")
async def project_detail(pid: str):
    p = db.one("SELECT * FROM projects WHERE id=?", (pid,))
    if not p:
        raise HTTPException(404, "Proyecto no encontrado")
    p["milestones"] = db.jload(p["milestones"], [])
    p["tasks"] = db.query("SELECT id,title,status,department,agent_id,kind,depends_on,summary,updated_at,started_at,finished_at,created_at FROM tasks WHERE project_id=? ORDER BY created_at", (pid,))
    p["messages"] = db.query("SELECT * FROM messages WHERE project_id=? ORDER BY ts", (pid,))
    p["memories"] = db.query("SELECT * FROM memories WHERE scope='project' AND scope_ref=?", (pid,))
    p["chat"] = db.query("SELECT * FROM chat WHERE channel=? ORDER BY id", (f"project:{pid}",))
    root = engine.get_task(p["root_task_id"]) if p["root_task_id"] else None
    p["report"] = root["deliverable"] if root and root["status"] == "COMPLETED" else None
    return p


# ---------------- Mensajería ----------------
@app.get("/api/messages")
async def list_messages(recipient: str = "", department: str = "", task: str = "", type: str = "", limit: int = 200):
    sql, p = "SELECT * FROM messages WHERE 1=1", []
    for col, val in (("recipient", recipient), ("department", department), ("task_id", task), ("type", type)):
        if val:
            sql += f" AND {col}=?"
            p.append(val)
    return db.query(sql + " ORDER BY ts DESC LIMIT ?", p + [min(limit, 1000)])


# ---------------- Chat interno ----------------
class ChatIn(BaseModel):
    text: str = Field(min_length=1, max_length=8000)


@app.get("/api/chat/{channel}")
async def chat_history(channel: str, limit: int = 200):
    return db.query("SELECT * FROM (SELECT * FROM chat WHERE channel=? ORDER BY id DESC LIMIT ?) ORDER BY id", (channel, limit))


@app.get("/api/chat")
async def chat_channels():
    return db.query("SELECT channel, COUNT(*) n, MAX(ts) last FROM chat GROUP BY channel ORDER BY last DESC")


@app.post("/api/chat/{channel}")
async def chat_send(channel: str, body: ChatIn):
    try:
        return await engine.handle_owner_chat(channel, body.text)
    except Exception as e:  # noqa: BLE001
        raise err(e)


# ---------------- Centralita y voz ----------------
class CallIn(BaseModel):
    extension: str
    mode: str = "TEXT"
    caller: str = "Propietario"


class SayIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class TransferIn(BaseModel):
    extension: str
    summary: str = ""


@app.get("/api/phone/extensions")
async def phone_extensions():
    return phone.extensions()


@app.get("/api/phone/calls")
async def phone_calls(limit: int = 100, q: str = "", status: str = "", mode: str = "", outcome: str = "", ext: str = ""):
    sql, p = "SELECT * FROM calls WHERE 1=1", []
    for col, val in (("status", status), ("mode", mode), ("outcome", outcome), ("extension", ext)):
        if val:
            sql += f" AND {col}=?"
            p.append(val)
    if q:
        sql += " AND (id LIKE ? OR caller_number LIKE ? OR caller_name LIKE ? OR transcript LIKE ? OR summary LIKE ?)"
        p += [f"%{q}%"] * 5
    rows = db.query(sql + " ORDER BY started_at DESC LIMIT ?", p + [min(limit, 500)])
    for r in rows:
        r["transcript"] = db.jload(r["transcript"], [])
        r["transfers"] = db.jload(r["transfers"], [])
    return rows


@app.get("/api/phone/calls/{cid}")
async def phone_call(cid: str):
    try:
        return phone._call(cid)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/phone/calls")
async def phone_start(body: CallIn):
    try:
        if body.mode == "VOICE" and not (voice.stt_available() and voice.mic_available()):
            raise RuntimeError("La voz no está instalada todavía. Usa el modo texto o ejecuta scripts/install_voice.sh")
        return phone.start(body.extension, body.caller, body.mode)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/phone/calls/{cid}/say")
async def phone_say(cid: str, body: SayIn):
    try:
        return await phone.say(cid, body.text)
    except Exception as e:  # noqa: BLE001
        raise err(e)


class HandsfreeIn(BaseModel):
    on: bool = True


@app.post("/api/phone/calls/{cid}/handsfree")
async def phone_handsfree(cid: str, body: HandsfreeIn):
    try:
        return phone.handsfree(cid, body.on)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.get("/api/voice/neural")
async def voice_neural():
    from . import neuralvoice
    st = neuralvoice.status()
    st["voices"] = await asyncio.to_thread(neuralvoice.voices) if st["ready"] else []
    return st


@app.post("/api/phone/calls/{cid}/voice-turn")
async def phone_voice_turn(cid: str):
    try:
        return await phone.voice_turn(cid)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/phone/calls/{cid}/transfer")
async def phone_transfer(cid: str, body: TransferIn):
    try:
        return phone.transfer(cid, body.extension, body.summary or "Transferida por el propietario", by="owner")
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/phone/calls/{cid}/followup")
async def phone_followup(cid: str):
    try:
        c = phone._call(cid)
        t = engine.create_task(f"Seguimiento de la llamada {cid}", f"Llamante: {c['caller_number'] or c['caller']}\nResumen: {c['summary'] or ''}",
                               creator="owner", department=agents.get(c["agent_id"])["department"] if c["agent_id"] else "RECEPTION", priority=2)
        db.execute("UPDATE calls SET task_id=? WHERE id=?", (t["id"], cid))
        phone.add_callback(cid, t["id"], t["department"], c["summary"] or "Seguimiento solicitado por el propietario", 2)
        return t
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/phone/calls/{cid}/end")
async def phone_end(cid: str):
    try:
        return phone.end(cid)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.get("/api/voice/status")
async def voice_status():
    return voice.status()


@app.get("/api/voice/mics")
async def voice_mics():
    """Micrófonos reales que ve la oficina ahora mismo y cuál está elegido."""
    try:
        devs = await asyncio.to_thread(voice.input_devices, True)
    except Exception as e:  # noqa: BLE001
        raise err(e)
    return {"devices": devs, "selected": db.get_setting("mic_device") or ""}


class MicIn(BaseModel):
    name: str = ""


@app.put("/api/voice/mic")
async def voice_mic_set(body: MicIn):
    devs = await asyncio.to_thread(voice.input_devices, True)
    if body.name and body.name not in [d["name"] for d in devs]:
        raise HTTPException(400, "Ese micrófono no está conectado ahora mismo")
    db.set_setting("mic_device", body.name)
    events.emit("voice.mic_selected", actor="owner", details={"name": body.name or "predeterminado del sistema"})
    return {"selected": body.name}


@app.post("/api/voice/mic-test")
async def voice_mic_test():
    try:
        return await asyncio.to_thread(voice.mic_test, 3.0)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"No se pudo usar el micrófono: {e}")


@app.get("/api/voice/voices")
async def voice_list():
    return voice.voices()


class VoiceTestIn(BaseModel):
    text: str = "Hola, soy tu oficina de Island Crew."
    voice: str = ""


@app.post("/api/voice/test")
async def voice_test(body: VoiceTestIn):
    try:
        return voice.speak(body.text, body.voice or None)
    except Exception as e:  # noqa: BLE001
        raise err(e)


# ---------------- Conocimiento ----------------
@app.get("/api/knowledge")
async def kb_list():
    rows = db.query("SELECT * FROM documents ORDER BY updated_at DESC")
    for r in rows:
        r["tags"] = db.jload(r["tags"], [])
    return rows


@app.post("/api/knowledge/upload")
async def kb_upload(files: List[UploadFile] = File(...), department: str = Form("ALL"), category: str = Form(""), tags: str = Form("")):
    out = []
    for f in files:
        data = await f.read()
        if len(data) > 25_000_000:
            raise HTTPException(400, f"{f.filename}: demasiado grande (máx. 25 MB)")
        try:
            text = knowledge.extract_text(f.filename or "doc.txt", data)
            title = (f.filename or "Documento").rsplit(".", 1)[0]
            out.append(knowledge.add_document(title, f.filename or "", text, department or "ALL", category,
                                              [t.strip() for t in tags.split(",") if t.strip()]))
        except Exception as e:  # noqa: BLE001
            raise err(e)
    return out


class DocIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    text: str = Field(min_length=5)
    department: str = "ALL"
    category: str = ""
    tags: List[str] = []


@app.post("/api/knowledge/text")
async def kb_text(body: DocIn):
    try:
        return knowledge.add_document(body.title, "", body.text, body.department, body.category, body.tags)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.get("/api/knowledge/search")
async def kb_search(q: str, department: str = ""):
    return knowledge.search(q, department or None, limit=10)


@app.post("/api/knowledge/reindex")
async def kb_reindex():
    return {"reindexed": await asyncio.to_thread(knowledge.reindex_all)}


@app.get("/api/knowledge/{doc_id}")
async def kb_get(doc_id: int):
    try:
        return {**knowledge.get_document(doc_id), "text": knowledge.document_text(doc_id)}
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.delete("/api/knowledge/{doc_id}")
async def kb_delete(doc_id: int):
    knowledge.delete_document(doc_id)
    return {"deleted": doc_id}


# ---------------- Memoria ----------------
class MemIn(BaseModel):
    scope: str
    scope_ref: Optional[str] = None
    content: str = Field(min_length=5, max_length=4000)
    ttl_days: Optional[float] = None


@app.get("/api/memory")
async def mem_list(scope: str = "", q: str = "", include_superseded: bool = False):
    sql, p = "SELECT * FROM memories WHERE 1=1", []
    if not include_superseded:
        sql += " AND superseded_by IS NULL"
    if scope:
        sql += " AND scope=?"
        p.append(scope)
    if q:
        sql += " AND content LIKE ?"
        p.append(f"%{q}%")
    return db.query(sql + " ORDER BY updated_at DESC LIMIT 500", p)


@app.post("/api/memory")
async def mem_add(body: MemIn):
    try:
        return knowledge.add_memory(body.scope, body.scope_ref, body.content, "owner", body.ttl_days)
    except Exception as e:  # noqa: BLE001
        raise err(e)


class MemUpd(BaseModel):
    content: str = Field(min_length=5, max_length=4000)


@app.put("/api/memory/{mid}")
async def mem_update(mid: int, body: MemUpd):
    return knowledge.update_memory(mid, body.content)


@app.delete("/api/memory/{mid}")
async def mem_delete(mid: int):
    knowledge.delete_memory(mid)
    return {"deleted": mid}


# ---------------- Modelos IA ----------------
class ModelIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)


@app.get("/api/models")
async def models():
    return {**(await llm.status()), "default": llm.current_model(), "recommended": config.RECOMMENDED_MODELS,
            "pulls": llm.pulls(), "hardware": system.hardware(), "ollama_installed": bool(shutil.which("ollama")),
            "ollama_url": config.OLLAMA_URL, "embed_model": knowledge.EMBED_MODEL}


@app.post("/api/models/pull")
async def model_pull(body: ModelIn):
    if body.name in llm.pulls() and not llm.pulls()[body.name]["done"]:
        raise HTTPException(400, "Ya se está descargando")
    if system.metrics()["disk_free_gb"] < 4:
        raise HTTPException(400, "No hay espacio suficiente en el disco (menos de 4 GB libres)")
    asyncio.create_task(llm.pull(body.name))
    return {"started": body.name}


@app.delete("/api/models/{name:path}")
async def model_delete(name: str, confirm: str = ""):
    if confirm != "BORRAR":
        raise HTTPException(400, "Confirma escribiendo BORRAR")
    try:
        await llm.delete(name)
        return {"deleted": name}
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/models/{action}")
async def model_action(action: str, body: ModelIn):
    try:
        if action == "load":
            await llm.load(body.name)
        elif action == "unload":
            await llm.unload(body.name)
        elif action == "default":
            db.set_setting("default_model", body.name)
            engine._llm_online_cache.update(ts=0.0)
            events.emit("model.default_changed", actor="owner", details=body.name)
            engine.kick()
        else:
            raise ValueError("Acción no válida")
        return {"ok": True, "default": llm.current_model()}
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/ollama/start")
async def ollama_start():
    exe = shutil.which("ollama") or ("/Applications/Ollama.app/Contents/Resources/ollama" if os.path.exists("/Applications/Ollama.app/Contents/Resources/ollama") else None) or (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe") if sys.platform == "win32" and os.path.exists(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")) else None)
    if not exe:
        raise HTTPException(400, "Ollama no está instalado. Ejecuta scripts/install.sh")
    if (await llm.status())["online"]:
        return {"started": False, "online": True}
    env = dict(os.environ)
    subprocess.Popen([exe, "serve"], stdout=open(config.LOG_DIR / "ollama.log", "a"), stderr=subprocess.STDOUT, env=env, start_new_session=True)
    for _ in range(20):
        await asyncio.sleep(0.5)
        if (await llm.status())["online"]:
            engine._llm_online_cache.update(ts=0.0)
            events.emit("system.llm", details="Ollama arrancado", outcome="ok")
            return {"started": True, "online": True}
    return {"started": True, "online": False}


# ---------------- Automatizaciones ----------------
class AutoIn(BaseModel):
    enabled: bool


@app.get("/api/automations")
async def autos():
    return db.query("SELECT * FROM automations ORDER BY name")


@app.put("/api/automations/{aid}")
async def auto_toggle(aid: str, body: AutoIn):
    db.execute("UPDATE automations SET enabled=? WHERE id=?", (1 if body.enabled else 0, aid))
    events.emit("automation.toggled", actor="owner", details={"id": aid, "enabled": body.enabled})
    return db.one("SELECT * FROM automations WHERE id=?", (aid,))


@app.post("/api/automations/{aid}/run")
async def auto_run(aid: str):
    try:
        return await asyncio.to_thread(automations.run, aid, True)
    except Exception as e:  # noqa: BLE001
        raise err(e)


# ---------------- Propuestas de mejora (con aprobación humana) ----------------
class DecideIn(BaseModel):
    approve: bool


@app.get("/api/proposals")
async def proposals():
    return db.query("SELECT * FROM proposals ORDER BY created_at DESC")


@app.post("/api/proposals/{pid}/decide")
async def proposal_decide(pid: int, body: DecideIn):
    p = db.one("SELECT * FROM proposals WHERE id=?", (pid,))
    if not p or p["status"] != "PROPOSED":
        raise HTTPException(400, "Propuesta no encontrada o ya decidida")
    db.execute("UPDATE proposals SET status=?, decided_at=? WHERE id=?", ("APPROVED" if body.approve else "REJECTED", time.time(), pid))
    if body.approve:
        knowledge.add_memory("company", None, f"Mejora aprobada por el propietario: {p['title']}\n{p['body'][:1500]}", "owner")
    events.emit("proposal.decided", actor="owner", details={"id": pid, "approved": body.approve})
    return db.one("SELECT * FROM proposals WHERE id=?", (pid,))


# ---------------- Analítica ----------------
@app.get("/api/analytics")
async def analytics():
    per_dep = db.query("SELECT department, COUNT(*) total, SUM(status='COMPLETED') completed, SUM(status='FAILED') failed, "
                       "SUM(attempts>1) retried, AVG(CASE WHEN status='COMPLETED' THEN finished_at-started_at END) avg_s, SUM(model_calls) model_calls "
                       "FROM tasks WHERE kind='WORK' GROUP BY department ORDER BY total DESC")
    per_agent = db.query("SELECT t.agent_id, a.name, a.department, COUNT(*) total, SUM(t.status='COMPLETED') completed, SUM(t.status='FAILED') failed, "
                         "AVG(CASE WHEN t.status='COMPLETED' THEN t.finished_at-t.started_at END) avg_s, SUM(t.model_calls) model_calls, "
                         "(SELECT COUNT(*) FROM messages m WHERE m.sender=t.agent_id) messages, "
                         "(SELECT COUNT(*) FROM tasks c WHERE c.creator=t.agent_id) delegations "
                         "FROM tasks t LEFT JOIN agents a ON a.id=t.agent_id WHERE t.agent_id IS NOT NULL GROUP BY t.agent_id ORDER BY completed DESC LIMIT 60")
    days = db.query("SELECT date(finished_at,'unixepoch','localtime') day, COUNT(*) n FROM tasks WHERE status='COMPLETED' AND finished_at>? GROUP BY day ORDER BY day",
                    (time.time() - 14 * 86400,))
    calls = db.one("SELECT COUNT(*) total, SUM(transfers!='[]') transferred, AVG(ended_at-started_at) avg_s FROM calls")
    return {"departments": per_dep, "agents": per_agent, "completed_by_day": days, "calls": calls,
            "messages": db.scalar("SELECT COUNT(*) FROM messages"), "model_calls": db.scalar("SELECT SUM(model_calls) FROM tasks") or 0,
            "api_cost_eur": 0}


# ---------------- Sistema, seguridad, registro, copias ----------------
@app.get("/api/system")
async def system_status():
    st = await llm.status()
    return {"metrics": system.metrics(), "hardware": system.hardware(), "version": config.VERSION,
            "services": {"backend": True, "database": config.DB_PATH.exists(), "ollama": st["online"],
                         "agent_runtime": bool(_bg) and not _bg[0].done(), "websocket_clients": events.client_count(),
                         "voice": voice.status(), "automations": bool(db.setting_int("automations_enabled"))},
            "running_models": st["running"], "running_tasks": engine.running_ids(),
            "errors": db.query("SELECT * FROM events WHERE outcome='error' ORDER BY id DESC LIMIT 20"),
            "data_dir": str(config.DATA_DIR), "backup_dir": str(system.backup_dir())}


@app.get("/api/security")
async def security():
    return {"settings": {k: db.get_setting(k) for k in config.DEFAULTS},
            "tools": agents.TOOLS,
            "matrix": [{"id": a["id"], "name": a["name"], "department": a["department"], "tools": db.jload(a["tools"], []), "autonomy": a["autonomy"]}
                       for a in db.query("SELECT * FROM agents ORDER BY department, name")],
            "approvals": db.query("SELECT id,title,department,agent_id,approval_action,updated_at FROM tasks WHERE status='APPROVAL_REQUIRED' ORDER BY priority, updated_at"),
            "audit": db.query("SELECT * FROM events WHERE type LIKE 'security.%' OR type LIKE 'approval.%' OR type LIKE 'agent.config%' ORDER BY id DESC LIMIT 50")}


class SettingsIn(BaseModel):
    values: Dict[str, str]


@app.put("/api/security/settings")
async def security_settings(body: SettingsIn):
    allowed = set(config.DEFAULTS) - {"emergency_stop"}
    for k, v in body.values.items():
        if k not in allowed:
            raise HTTPException(400, f"Ajuste no permitido: {k}")
        if k not in config.TEXT_SETTINGS and not str(v).isdigit():
            raise HTTPException(400, f"{k} debe ser un número")
        db.set_setting(k, v)
    events.emit("security.settings_changed", actor="owner", details=body.values)
    engine.kick()
    return {k: db.get_setting(k) for k in config.DEFAULTS}


class StopIn(BaseModel):
    on: bool


@app.post("/api/security/emergency")
async def emergency(body: StopIn):
    return engine.emergency_stop(body.on)


@app.get("/api/events")
async def list_events(q: str = "", type: str = "", agent: str = "", outcome: str = "", limit: int = 200, offset: int = 0):
    sql, p = "SELECT * FROM events WHERE 1=1", []
    if q:
        sql += " AND (details LIKE ? OR task_id LIKE ? OR type LIKE ?)"
        p += [f"%{q}%"] * 3
    if type:
        sql += " AND type LIKE ?"
        p.append(f"{type}%")
    if agent:
        sql += " AND agent=?"
        p.append(agent)
    if outcome:
        sql += " AND outcome=?"
        p.append(outcome)
    total = db.scalar(sql.replace("SELECT *", "SELECT COUNT(*)"), p)
    return {"total": total, "items": db.query(sql + " ORDER BY id DESC LIMIT ? OFFSET ?", p + [min(limit, 500), offset])}


@app.get("/api/backups")
async def backups():
    return {"items": system.list_backups(), "dir": str(system.backup_dir())}


@app.post("/api/backups")
async def backup_now():
    return await asyncio.to_thread(system.create_backup, "manual")


class RestoreIn(BaseModel):
    name: str
    confirm: str


@app.post("/api/backups/restore")
async def backup_restore(body: RestoreIn):
    try:
        return await asyncio.to_thread(system.restore_backup, body.name, body.confirm)
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.get("/api/export")
async def export():
    return system.export_data()


# ---------------- Centralita real (Asterisk) ----------------
@app.get("/api/pbx/register", response_class=PlainTextResponse)
async def pbx_register(uuid: str, ext: str, cid: str = "", name: str = "", chan: str = ""):
    return phone.sip_register(uuid, ext, cid, name, chan)


@app.get("/api/pbx/route", response_class=PlainTextResponse)
async def pbx_route(ext: str, uuid: str = ""):
    if ext == "vm":
        return "MSG"
    r = pbx.route(ext)
    if r == "QUEUE" and uuid:
        phone.mark_human(uuid, ext)
    events.emit("pbx.route", details={"ext": ext, "uuid": uuid, "route": r})
    return r


@app.get("/api/pbx/next", response_class=PlainTextResponse)
async def pbx_next(uuid: str):
    return phone.take_next(uuid)


@app.get("/api/pbx/summary", response_class=PlainTextResponse)
async def pbx_summary(uuid: str):
    return phone.short_summary(uuid)


@app.get("/api/pbx/human_failed", response_class=PlainTextResponse)
async def pbx_human_failed(uuid: str, ext: str = "", status: str = ""):
    return phone.human_failed(uuid, ext, status)


# ---------------- Centro de atención: registro de transferencias y equipo humano ----------------
class StaffIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    role: str = Field("", max_length=80)
    department: Optional[str] = None
    sip_username: Optional[str] = None
    enabled: bool = True
    hours: str = Field("", max_length=40)
    can_callback: bool = True


@app.get("/api/voicecenter/registry")
async def vc_registry():
    reg = voicecenter.registry()
    for r in reg["ai"]:  # voz que se usará DE VERDAD (la primera de la lista que esté instalada en el Mac)
        from . import neuralvoice
        if neuralvoice.is_neural(r["voice"]) and neuralvoice.installed():
            parts, _fb = neuralvoice.parse(r["voice"])
            r["voice_effective"] = "Voz neuronal: " + " + ".join(f"{n}" + (f" {round(w * 100)} %" if len(parts) > 1 else "") for n, w in parts)
        else:
            r["voice_effective"] = voice.pick_voice("es", r["voice"]) if voice.tts_available() else None
        r["transfer_targets"] = db.jload(agents.get(r["agent_id"]).get("transfer_targets"), []) or []
    reg["installed_voices"] = [v["name"] for v in voice.voices() if v["lang"].startswith("es")]
    return reg


@app.get("/api/staff")
async def staff_list():
    return voicecenter.registry()["humans"]


@app.post("/api/staff")
async def staff_create(body: StaffIn):
    try:
        return voicecenter.save_staff(body.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.put("/api/staff/{sid}")
async def staff_update(sid: int, body: StaffIn):
    if not voicecenter.staff_member(sid):
        raise HTTPException(404, "Persona no encontrada")
    try:
        return voicecenter.save_staff(body.model_dump(), sid)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.delete("/api/staff/{sid}")
async def staff_delete(sid: int):
    if not voicecenter.staff_member(sid):
        raise HTTPException(404, "Persona no encontrada")
    voicecenter.delete_staff(sid)
    return {"ok": True}


@app.get("/api/pbx/hangup", response_class=PlainTextResponse)
async def pbx_hangup(uuid: str, cause: str = ""):
    phone.end_by_uuid(uuid, f"Colgada (causa {cause})")
    return "OK"


@app.get("/api/pbx/status")
async def pbx_status(force: bool = False):
    st = await pbx.status(force=force)
    calls = db.query("SELECT id,status,extension,caller_number,caller_name,agent_id,started_at,queue_wait_s,mode FROM calls WHERE status IN ('ACTIVE','QUEUED') ORDER BY started_at")
    today = time.time() - 86400
    stats = db.one("SELECT COUNT(*) total, SUM(outcome='ABANDONED') missed, SUM(outcome='TRANSFERRED') transferred, SUM(outcome='HUMAN') human, "
                   "SUM(outcome='MESSAGE') messages, SUM(outcome='FAILED') failed, AVG(ended_at-started_at) avg_s, AVG(queue_wait_s) avg_wait "
                   "FROM calls WHERE started_at>?", (today,))
    failed_tr = db.scalar("SELECT COUNT(*) FROM events WHERE type='call.transfer_failed' AND ts>?", (today,))
    return {**st, "office_calls": calls, "ai_sessions": audiosocket.active_sessions(), "max_ai_calls": db.setting_int("max_ai_calls"),
            "stats_24h": {**(stats or {}), "failed_transfers": failed_tr}, "voice": voice.status(),
            "alerts": db.query("SELECT * FROM events WHERE (type LIKE 'pbx.%' OR type LIKE 'call.%') AND outcome IN ('error','warning') ORDER BY id DESC LIMIT 10")}


@app.post("/api/pbx/control/{action}")
async def pbx_action(action: str):
    try:
        if action == "start":
            return await pbx.start(owner_token())
        if action == "stop":
            return await pbx.stop()
        if action == "restart":
            return await pbx.restart_asterisk()
        if action == "reload":
            return {"result": await pbx.reload_config(owner_token())}
        raise ValueError("Acción no válida")
    except Exception as e:  # noqa: BLE001
        raise err(e)


class AccountIn(BaseModel):
    username: str = Field(pattern=r"^10\d\d$")
    label: str = Field(min_length=2, max_length=40)
    departments: List[str] = []
    is_owner: bool = False


@app.get("/api/pbx/accounts")
async def pbx_accounts():
    st = await pbx.status()
    return {"accounts": pbx.accounts(), "server": st.get("vm_ip"), "port": 5060, "state": st["state"]}


@app.post("/api/pbx/accounts")
async def pbx_account_save(body: AccountIn):
    try:
        a = pbx.save_account(body.username, body.label, body.departments, body.is_owner)
        if (await pbx.status())["state"] == "CONNECTED":
            await pbx.reload_config(owner_token())
        return a
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.delete("/api/pbx/accounts/{username}")
async def pbx_account_delete(username: str, confirm: str = ""):
    if confirm != "BORRAR":
        raise HTTPException(400, "Confirma escribiendo BORRAR")
    try:
        pbx.delete_account(username)
        if (await pbx.status())["state"] == "CONNECTED":
            await pbx.reload_config(owner_token())
        return {"deleted": username}
    except Exception as e:  # noqa: BLE001
        raise err(e)


@app.post("/api/pbx/accounts/{username}/password")
async def pbx_account_password(username: str):
    pw = pbx.reset_password(username)
    if (await pbx.status())["state"] == "CONNECTED":
        await pbx.reload_config(owner_token())
    return {"username": username, "password": pw}


@app.get("/api/pbx/tests")
async def pbx_tests():
    return telephony_tests.results()


class TestsIn(BaseModel):
    only: List[str] = []


@app.post("/api/pbx/tests")
async def pbx_tests_run(body: TestsIn = TestsIn()):
    if telephony_tests.STATE["running"]:
        raise HTTPException(400, "Ya hay pruebas en marcha")
    asyncio.create_task(telephony_tests.run_all(owner_token(), body.only or None))
    return {"started": True}


@app.get("/api/callbacks")
async def callbacks(status: str = ""):
    phone.sync_callbacks()
    sql, p = "SELECT * FROM callbacks", []
    if status:
        sql += " WHERE status=?"
        p.append(status)
    return db.query(sql + " ORDER BY CASE status WHEN 'REQUESTED' THEN 0 WHEN 'ASSIGNED' THEN 1 WHEN 'IN_PROGRESS' THEN 2 ELSE 3 END, priority, created_at DESC LIMIT 300", p)


class CbIn(BaseModel):
    status: str


@app.put("/api/callbacks/{cbid}")
async def callback_update(cbid: int, body: CbIn):
    if body.status not in ("REQUESTED", "ASSIGNED", "IN_PROGRESS", "COMPLETED", "FAILED"):
        raise HTTPException(400, "Estado no válido")
    db.execute("UPDATE callbacks SET status=?, updated_at=? WHERE id=?", (body.status, time.time(), cbid))
    events.emit("callback.updated", actor="owner", details={"id": cbid, "status": body.status})
    return db.one("SELECT * FROM callbacks WHERE id=?", (cbid,))


@app.get("/api/phone/recordings/{name}")
async def recording(name: str):
    if "/" in name or not name.endswith(".wav"):
        raise HTTPException(400, "Nombre no válido")
    p = config.RECORDINGS_DIR / name
    if not p.exists():
        raise HTTPException(404, "Grabación no encontrada")
    events.emit("call.recording_accessed", actor="owner", details=name)
    return FileResponse(str(p), media_type="audio/wav")


@app.delete("/api/phone/recordings/{name}")
async def recording_delete(name: str):
    if "/" in name or not name.endswith(".wav"):
        raise HTTPException(400, "Nombre no válido")
    p = config.RECORDINGS_DIR / name
    if p.exists():
        p.unlink()
    events.emit("call.recording_deleted", actor="owner", details=name)
    return {"deleted": name}


# ---------------- Relleno con IA de cajas de texto ----------------
FILL_FIELDS = {
    "task": ["title", "description", "criteria", "expected"],
    "project": ["name", "objective", "milestones"],
    "agent": ["name", "position", "role", "instructions", "personality", "style", "call_prompt"],
    "staff": ["name", "role"],
    "memory": ["content"],
    "document": ["title", "text"],
}


class FillIn(BaseModel):
    form: str
    fields: List[str] = []
    context: Dict[str, Any] = {}


@app.post("/api/ai/fill")
async def ai_fill(body: FillIn):
    if body.form not in FILL_FIELDS:
        raise HTTPException(400, "Formulario no válido")
    fields = [f for f in (body.fields or FILL_FIELDS[body.form]) if f in FILL_FIELDS[body.form]]
    import random
    seed = random.randint(1, 10_000)
    prompt = (f"Propón valores útiles y realistas para un formulario «{body.form}» de la oficina virtual Island Crew "
              f"(empresa canaria de marketing, apps y música para negocios de hostelería). Variante creativa nº {seed}.\n"
              f"Contexto actual del formulario: {db.jdump(body.context)}\nRellena SOLO estos campos: {fields}. "
              "Respeta lo que ya esté escrito y compleméntalo. Listas como arrays de strings. Español de España, tuteo. "
              "Responde SOLO JSON con esas claves.")
    try:
        out = await llm.chat_json([{"role": "user", "content": prompt}], temperature=0.9)
    except Exception as e:  # noqa: BLE001
        raise err(e)
    return {k: out.get(k) for k in fields if k in out}


# ---------------- WebSocket ----------------
@app.websocket("/ws")
async def ws(websocket: WebSocket):
    tok = websocket.query_params.get("t", "")
    if not secrets.compare_digest(tok, owner_token()):
        await websocket.close(code=4401)
        return
    await websocket.accept()
    q = events.subscribe()
    try:
        await websocket.send_json({"type": "hello", "data": {"version": config.VERSION}})
        while True:
            msg = await q.get()
            await websocket.send_json(msg)
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        events.unsubscribe(q)


# ---------------- Interfaz ----------------
@app.get("/")
async def index():
    """La interfaz se sirve con la versión de cada archivo en la URL: tras una actualización la ventana carga
    siempre el código nuevo (antes podía quedarse con el JavaScript antiguo en caché y los botones nuevos no hacían nada)."""
    import re as _re
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")

    def _v(m):
        f = FRONTEND / m.group(1)
        stamp = int(f.stat().st_mtime) if f.exists() else 0
        return f'/static/{m.group(1)}?v={config.VERSION}-{stamp}'
    html = _re.sub(r'/static/([\w./-]+\.(?:js|css))', _v, html)
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


@app.middleware("http")
async def _no_stale_assets(request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache"
    return resp


if FRONTEND.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND)), name="static")

# ---------- CRM de la centralita: llamantes, pedidos, bitácora y Excel ----------
@app.get("/api/crm/contacts")
async def crm_contacts():
    return crm.contacts()


@app.get("/api/crm/bitacora")
async def crm_bitacora(day: str = ""):
    return crm.bitacora(day)


@app.get("/api/crm/leads")
async def crm_leads():
    crm._init()
    return db.query("SELECT l.*, k.name, k.phone, k.business, k.whatsapp FROM leads l LEFT JOIN contacts k ON k.id=l.contact_id ORDER BY l.ts DESC LIMIT 500")


class LeadIn(BaseModel):
    status: str


@app.put("/api/crm/leads/{lid}")
async def crm_lead_update(lid: int, body: LeadIn):
    db.execute("UPDATE leads SET status=? WHERE id=?", (body.status[:20], lid))
    return {"ok": True}


@app.get("/api/crm/excel")
async def crm_excel():
    p = crm.export_excel()
    return FileResponse(str(p), filename=p.name, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.post("/api/crm/excel/open")
async def crm_excel_open():
    p = crm.export_excel()
    (os.startfile(str(p)) if sys.platform == "win32" else subprocess.Popen(["open", str(p)]))
    return {"ok": True, "path": str(p)}



# ---------------------------------------------------------------- MAX PROFESSIONAL (identidad CAREER, vault aislado)
class CareerStart(BaseModel):
    position: str = ""
    context: str = ""
    explicit: Optional[str] = None


class CareerFact(BaseModel):
    status: Optional[str] = None
    text: Optional[str] = None
    profile: Optional[str] = None
    category: Optional[str] = None


def _career(fn, *a, **k):
    try:
        return fn(*a, **k)
    except career.FirewallError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/career/session")
async def career_session(b: CareerStart):
    return _career(career.start_session, b.position, b.context, b.explicit)


@app.post("/api/career/session/{sid}/switch/{mode}")
async def career_switch(sid: str, mode: str):
    return _career(career.switch, sid, mode)


@app.delete("/api/career/session/{sid}")
async def career_end(sid: str):
    career.end_session(sid)
    return {"ok": True}


@app.get("/api/career/session/{sid}/facts")
async def career_facts(sid: str, profile: str = ""):
    return _career(career.list_facts, sid, profile or None)


@app.get("/api/career/session/{sid}/retrieve")
async def career_retrieve(sid: str, q: str):
    return _career(career.retrieve, sid, q)


@app.get("/api/career/session/{sid}/gaps")
async def career_gaps(sid: str):
    return {"gaps": _career(career.gaps, sid), "conflicts": _career(career.conflicts, sid)}


@app.put("/api/career/session/{sid}/facts/{fid}")
async def career_fact_update(sid: str, fid: int, b: CareerFact):
    _career(career.set_status, sid, fid, b.status or "CONFIRMED", b.text)
    return {"ok": True}


@app.post("/api/career/session/{sid}/facts")
async def career_fact_add(sid: str, b: CareerFact):
    return {"id": _career(career.add_fact, sid, b.profile or "SHARED", b.category or "otros", b.text or "")}


# ---- Max Professional: resolución de discrepancias + simulador de entrevistas
from . import interview  # noqa: E402


class ResolveIn(BaseModel):
    resolution: str
    explanation: str = ""


class IvStart(BaseModel):
    kind: str
    role: str = ""
    company: str = ""
    jd: str = ""
    lang: str = "es"
    difficulty: str = "professional"
    feedback: str = "per_answer"
    minutes: int = 15


class IvAnswer(BaseModel):
    text: str = ""


@app.put("/api/career/session/{sid}/conflicts/{tema}")
async def career_resolve(sid: str, tema: str, b: ResolveIn):
    _career(career.resolve, sid, tema, b.resolution, b.explanation)
    return {"ok": True}


@app.post("/api/career/session/{sid}/interviews")
async def iv_start(sid: str, b: IvStart):
    return _career(interview.start, sid, b.kind, b.role, b.company, b.jd, b.lang, b.difficulty, b.feedback, b.minutes)


@app.get("/api/career/session/{sid}/interviews")
async def iv_history(sid: str):
    return _career(interview.history, sid)


@app.post("/api/career/session/{sid}/interviews/{iid}/question")
async def iv_question(sid: str, iid: int):
    try:
        return await interview.next_question(sid, iid)
    except career.FirewallError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/career/session/{sid}/interviews/{iid}/answer")
async def iv_answer(sid: str, iid: int, b: IvAnswer):
    try:
        return await interview.answer(sid, iid, b.text)
    except career.FirewallError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/career/session/{sid}/interviews/{iid}/finish")
async def iv_finish(sid: str, iid: int):
    return _career(interview.finish, sid, iid)


@app.delete("/api/career/session/{sid}/interviews/{iid}")
async def iv_delete(sid: str, iid: int):
    _career(interview.delete, sid, iid)
    return {"ok": True}


# ---- Max Professional: Opportunity Radar (importación manual; sin conectores en vivo)
from . import radar  # noqa: E402


class JobIn(BaseModel):
    raw: str
    title: str = ""
    employer: str = ""
    country: str = ""
    city: str = ""
    url: str = ""


class StatusIn(BaseModel):
    status: str
    note: str = ""


@app.post("/api/career/session/{sid}/radar/import")
async def radar_import(sid: str, b: JobIn):
    return _career(radar.import_job, sid, b.raw, title=b.title, employer=b.employer, country=b.country, city=b.city, url=b.url)


@app.get("/api/career/session/{sid}/radar")
async def radar_list(sid: str):
    return {"items": _career(radar.list_opps, sid), "kpis": _career(radar.kpis, sid)}


@app.get("/api/career/session/{sid}/radar/{oid}")
async def radar_analyze(sid: str, oid: int, profile: str = ""):
    return _career(radar.analyze, sid, oid, profile or None)


@app.put("/api/career/session/{sid}/radar/{oid}/status")
async def radar_status(sid: str, oid: int, b: StatusIn):
    _career(radar.set_status, sid, oid, b.status, b.note)
    return {"ok": True, "timeline": _career(radar.timeline, sid, oid)}


# ---------------------------------------------------------------- Business Office (Crew Command)
from . import biz  # noqa: E402


class CmdIn(BaseModel):
    text: str


class BizIn(BaseModel):
    name: str
    btype: str = "Other"
    location: str = ""
    website: str = ""
    notes: str = ""


class OppIn(BaseModel):
    business_id: int
    kind: str
    position: str = ""
    workers: int = 0
    urgency: str = ""
    objective: str = ""
    next_step: str = ""


def _biz(fn, *a, **k):
    try:
        return fn(*a, **k)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/biz/command")
async def biz_command(b: CmdIn):
    return _biz(biz.submit, b.text)


@app.get("/api/biz/tasks")
async def biz_tasks():
    return {"items": biz.tasks()}


@app.post("/api/biz/tasks/{tid}/cancel")
async def biz_cancel(tid: int):
    return _biz(biz.cancel, tid)


@app.get("/api/biz/approvals")
async def biz_approvals():
    return {"items": biz.approvals()}


@app.post("/api/biz/approvals/{aid}/{decision}")
async def biz_decide(aid: int, decision: str):
    if decision not in ("approve", "reject"):
        raise HTTPException(400, "decisión inválida")
    return _biz(biz.decide, aid, decision == "approve")


@app.get("/api/biz/kpis")
async def biz_kpis():
    return biz.kpis()


@app.post("/api/biz/businesses")
async def biz_add_business(b: BizIn):
    return _biz(biz.add_business, b.name, b.btype, b.location, b.website, "manual", b.notes)


@app.post("/api/biz/opportunities")
async def biz_add_opp(b: OppIn):
    return _biz(biz.add_opportunity, b.business_id, b.kind, b.position, b.workers, b.urgency, b.objective, b.next_step)


@app.get("/api/biz/opportunities")
async def biz_opps(kind: str = ""):
    return {"items": biz.list_opps(kind)}


@app.put("/api/biz/opportunities/{oid}/status")
async def biz_opp_status(oid: int, b: StatusIn):
    _biz(biz.move, oid, b.status, b.note)
    return {"ok": True, "timeline": biz.timeline(oid)}


# ---------------------------------------------------------------- Liberar espacio / disco externo
from . import housekeeping  # noqa: E402


class CleanIn(BaseModel):
    categories: List[str]
    days: int = 30


class MigrateIn(BaseModel):
    volume: str


@app.get("/api/housekeeping")
async def hk_scan(days: int = 30):
    return housekeeping.scan(days)


@app.post("/api/housekeeping/clean")
async def hk_clean(b: CleanIn):
    try:
        return housekeeping.clean(b.categories, b.days)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/housekeeping/migrate")
async def hk_migrate(b: MigrateIn):
    try:
        return housekeeping.migrate(b.volume)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/housekeeping/migrate")
async def hk_job():
    return housekeeping.JOB


@app.post("/api/housekeeping/internal")
async def hk_internal():
    return housekeeping.back_to_internal()


# ---------------------------------------------------------------- Marca / White Label (por instalación)
from . import brand  # noqa: E402


@app.get("/api/brand")
async def brand_get():
    return {**brand.public(), "warnings": brand.readiness()}


@app.put("/api/brand")
async def brand_put(request: Request):
    try:
        return {**brand.save(await request.json()), "warnings": brand.readiness()}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/brand/logo")
async def brand_logo(file: UploadFile = File(...)):
    try:
        return {"ext": brand.set_logo(await file.read(1_000_001))}
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/brand/logo")
async def brand_logo_get():
    return FileResponse(str(brand.logo_path()))


# ---- Correo y citas de Maya (notify.py) ----
from . import notify  # noqa: E402


@app.get("/api/mail/outbox")
def api_mail_outbox():
    return {"smtp": notify.smtp_configured(), "from": notify.FROM(), "items": notify.outbox()}


@app.post("/api/mail/{oid}/approve")
def api_mail_approve(oid: int):
    return notify.approve(oid)


@app.post("/api/mail/{oid}/reject")
def api_mail_reject(oid: int):
    notify.reject(oid)
    return {"ok": True}


@app.post("/api/mail/retry")
def api_mail_retry():
    return {"sent": notify.retry_pending()}


@app.post("/api/mail/draft")
def api_mail_draft(payload: dict):
    return {"id": notify.draft_client_mail(payload["to"], payload["subject"], payload["body"], payload.get("call_id"))}


@app.post("/api/mail/followup")
def api_mail_followup():
    return {"id": notify.daily_followup()}


@app.get("/api/agenda/slots")
def api_agenda_slots():
    return {"slots": [__import__("datetime").datetime.fromtimestamp(t).isoformat() for t in notify.free_slots()]}


@app.post("/api/agenda/book")
def api_agenda_book(payload: dict):
    return notify.book(float(payload["start_ts"]), payload.get("name", ""), payload.get("phone", ""), payload.get("email", ""),
                       payload.get("topic", ""), payload.get("call_id"))
