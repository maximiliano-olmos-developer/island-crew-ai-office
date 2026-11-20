"""Centro de automatizaciones nativo (sin n8n): tareas programadas y por evento conectadas al motor real."""
import asyncio
import time
from typing import Any, Callable, Dict, Optional

from . import agents, db, engine, events, knowledge, llm, phone, system, telephony_tests

# id, nombre, disparador, programación
SEED = [
    ("backup", "Copia de seguridad", "schedule", "daily 23:30"),
    ("blocked_alert", "Alerta de tareas bloqueadas", "schedule", "every 15"),
    ("daily_report", "Informe diario", "schedule", "daily 19:00"),
    ("error_alert", "Alerta de errores de agentes", "event", "agent.error"),
    ("health_check", "Comprobación de salud", "schedule", "every 5"),
    ("memory_cleanup", "Limpieza de memoria caducada", "schedule", "daily 03:00"),
    ("morning_briefing", "Briefing matutino", "schedule", "daily 08:00"),
    ("performance_review", "Análisis de rendimiento y propuestas de mejora", "schedule", "weekly 5 17:00"),
    ("task_completed", "Aviso de tarea completada", "event", "task.completed"),
    ("weekly_report", "Informe semanal", "schedule", "weekly 1 09:00"),
    ("voicemail_scan", "Buzón de voz → tareas y devoluciones", "schedule", "every 1"),
    ("call_retention", "Retención de grabaciones y transcripciones", "schedule", "daily 03:30"),
]


def seed() -> None:
    for aid, name, trig, sch in SEED:
        # last_run = ahora: la primera ejecución será en su próxima hora programada (no al instalar)
        db.execute("INSERT OR IGNORE INTO automations(id,name,trigger,schedule,enabled,last_run) VALUES(?,?,?,?,1,?)", (aid, name, trig, sch, time.time()))


def _snapshot_text() -> str:
    lines = [engine.company_snapshot()]
    for d in agents.departments():
        done = db.scalar("SELECT COUNT(*) FROM tasks WHERE department=? AND status='COMPLETED' AND finished_at>?", (d["code"], time.time() - 86400))
        open_ = db.scalar("SELECT COUNT(*) FROM tasks WHERE department=? AND status NOT IN ('COMPLETED','FAILED','CANCELLED')", (d["code"],))
        lines.append(f"{d['name']}: {done} completadas en 24 h, {open_} abiertas")
    return "\n".join(lines)


def _report_task(title: str, focus: str) -> str:
    t = engine.create_task(title, f"{focus}\n\nDatos reales de la oficina:\n{_snapshot_text()}", creator="automation",
                           agent_id="ceo", priority=3, expected=["Resumen ejecutivo", "Lo que necesita la atención del propietario"],
                           criteria="Basado únicamente en los datos reales aportados")
    return f"Creada {t['id']}"


def _blocked() -> str:
    old = time.time() - 1800
    rows = db.query("SELECT id,title,status FROM tasks WHERE status IN ('BLOCKED','WAITING','APPROVAL_REQUIRED') AND updated_at<?", (old,))
    for r in rows:
        events.emit("system.alert", task_id=r["id"], details=f"{r['id']} lleva más de 30 min en {r['status']}: {r['title']}", outcome="warning")
    return f"{len(rows)} tareas detenidas"


def _health() -> str:
    m = system.metrics()
    issues = []
    if m["disk_free_gb"] < 5:
        issues.append(f"Queda poco disco ({m['disk_free_gb']} GB)")
    if m["ram_percent"] > 92:
        issues.append(f"RAM al {m['ram_percent']} %")
    if not asyncio.run(engine.llm_online(force=True)):  # comprobación real, no la caché
        issues.append("IA local no disponible (Ollama apagado o falta el modelo)")
    for i in issues:
        events.emit("system.alert", details=i, outcome="warning")
    return "OK" if not issues else "; ".join(issues)


def _perf() -> str:
    rows = db.query("SELECT agent_id, COUNT(*) n, SUM(status='FAILED') f, SUM(attempts) att FROM tasks WHERE agent_id IS NOT NULL GROUP BY agent_id")
    stats = "\n".join(f"{r['agent_id']}: {r['n']} tareas, {r['f']} fallidas, {r['att']} intentos" for r in rows) or "Sin datos todavía"
    t = engine.create_task("Propuesta de mejora: rendimiento semanal",
                           "Analiza el rendimiento real y propone mejoras concretas (instrucciones de agentes, flujos, automatizaciones). "
                           "NO cambies permisos ni seguridad: solo propón.\n\nDatos:\n" + stats,
                           creator="automation", agent_id="performance_analyst", priority=4,
                           expected=["Diagnóstico", "Propuestas numeradas"])
    return f"Creada {t['id']}"


JOBS: Dict[str, Callable[[], str]] = {
    "backup": lambda: system.create_backup("auto")["name"],
    "blocked_alert": _blocked,
    "daily_report": lambda: _report_task("Informe diario de actividad", "Resume el día: qué se ha completado, qué falla y qué queda pendiente."),
    "health_check": _health,
    "memory_cleanup": lambda: f"{knowledge.purge_expired()} memorias caducadas eliminadas",
    "morning_briefing": lambda: _report_task("Briefing matutino", "Prepara el briefing de la mañana: prioridades del día, bloqueos y decisiones pendientes."),
    "performance_review": _perf,
    "weekly_report": lambda: _report_task("Informe semanal de la empresa", "Resume la semana por departamento y propone prioridades para la siguiente."),
    "error_alert": lambda: "Alerta registrada",
    "voicemail_scan": lambda: f"{telephony_tests.scan_voicemail()} mensajes nuevos · {phone.sync_callbacks()} devoluciones actualizadas",
    "call_retention": lambda: f"{phone.purge_old()} elementos eliminados por retención",
    "task_completed": lambda: "Aviso registrado",
}

SAFE_DURING_STOP = {"backup", "health_check", "memory_cleanup", "blocked_alert", "error_alert", "call_retention"}


def run(aid: str, manual: bool = False) -> Dict[str, Any]:
    a = db.one("SELECT * FROM automations WHERE id=?", (aid,))
    if not a:
        raise KeyError("Automatización no encontrada")
    if db.setting_int("emergency_stop") and aid not in SAFE_DURING_STOP:
        raise RuntimeError("Parada de emergencia activa: automatización bloqueada")
    try:
        result, outcome = JOBS[aid](), "ok"
    except Exception as e:  # noqa: BLE001
        result, outcome = f"Error: {e}", "error"
    db.execute("UPDATE automations SET last_run=?, last_result=?, runs=runs+1 WHERE id=?", (time.time(), result[:300], aid))
    if aid == "voicemail_scan" and result.startswith("0 mensajes nuevos · 0") and not manual:
        return db.one("SELECT * FROM automations WHERE id=?", (aid,))
    events.emit("automation.run", actor="owner" if manual else "automation", details={"id": aid, "result": result[:200]}, outcome=outcome)
    return db.one("SELECT * FROM automations WHERE id=?", (aid,))


def _due(a: Dict[str, Any], now: float) -> bool:
    sch = (a["schedule"] or "").split()
    last = a["last_run"] or 0
    lt = time.localtime(now)
    if sch[0] == "every":
        return now - last >= int(sch[1]) * 60
    hh, mm = map(int, sch[-1].split(":"))
    target = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
    if sch[0] == "weekly" and (lt.tm_wday + 1) != int(sch[1]):
        return False
    return now >= target and last < target


def on_event(payload: Dict[str, Any]) -> None:
    if not db.setting_int("automations_enabled"):
        return
    for a in db.query("SELECT * FROM automations WHERE trigger='event' AND enabled=1 AND schedule=?", (payload["type"],)):
        db.execute("UPDATE automations SET last_run=?, last_result=?, runs=runs+1 WHERE id=?",
                   (time.time(), f"{payload['type']} · {payload.get('task_id') or payload.get('agent') or ''}", a["id"]))


async def loop() -> None:
    while True:
        await asyncio.sleep(30)
        try:
            if not db.setting_int("automations_enabled"):
                continue
            now = time.time()
            for a in db.query("SELECT * FROM automations WHERE trigger='schedule' AND enabled=1"):
                if _due(a, now) and not (db.setting_int("emergency_stop") and a["id"] not in SAFE_DURING_STOP):
                    if a["id"] in ("morning_briefing", "daily_report", "weekly_report", "performance_review") and not await engine.llm_online(force=True):
                        continue
                    await asyncio.to_thread(run, a["id"])
        except Exception as e:  # noqa: BLE001
            events.emit("system.error", details=f"Automatizaciones: {e}", outcome="error")


def completion_hook(t: Dict[str, Any]) -> None:
    """Los informes de mejora completados se convierten en propuestas que el propietario aprueba o rechaza."""
    if t["title"].startswith("Propuesta de mejora") and t["deliverable"]:
        db.execute("INSERT INTO proposals(agent_id,kind,title,body,created_at) VALUES(?,?,?,?,?)",
                   (t["agent_id"], "note", t["title"], t["deliverable"], time.time()))
        events.emit("proposal.created", agent=t["agent_id"], task_id=t["id"], details=t["title"])
