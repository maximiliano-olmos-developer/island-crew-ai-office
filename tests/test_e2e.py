"""Pruebas de extremo a extremo sobre la API real, el motor real y la base de datos real."""
from conftest import wait_for


def task(client, tid):
    return client.get(f"/api/tasks/{tid}").json()


# --- Base ---
def test_health_and_auth(client):
    from fastapi.testclient import TestClient
    from app import main
    assert client.get("/api/health").json()["ok"]
    anon = TestClient(main.app)
    r = anon.get("/api/dashboard")
    assert r.status_code == 401
    ev = client.get("/api/events?type=security.denied").json()
    assert ev["total"] >= 1  # E2E 7: bloqueado y registrado


def test_company_seeded(client):
    b = client.get("/api/bootstrap").json()
    assert len(b["departments"]) == 16  # 11 de la oficina + 5 especialistas de voz
    assert len(b["agents"]) == 53
    codes = {d["code"]: d["extension"] for d in b["departments"]}
    assert codes["RECEPTION"] == "100" and codes["OPERATIONS"] == "950"


# --- E2E 1: el propietario crea una tarea ---
def test_e2e_owner_creates_task(client):
    r = client.post("/api/tasks", json={"title": "Redactar argumentario para restaurantes", "department": "SALES",
                                        "expected": ["Argumentario"], "priority": 2})
    assert r.status_code == 200, r.text
    tid = r.json()["id"]
    assert r.json()["agent_id"]
    t = wait_for(lambda: (lambda x: x if x["status"] == "COMPLETED" else None)(task(client, tid)))
    assert len(t["deliverable"]) > 120
    assert t["review"]["approved"] is True
    assert client.get(f"/api/tasks/{tid}/deliverable").status_code == 200


def test_validation(client):
    assert client.post("/api/tasks", json={"title": "x"}).status_code == 422
    assert client.post("/api/tasks", json={"title": "Tarea válida", "department": "NOPE"}).status_code == 400


# --- E2E 2: colaboración entre departamentos ---
def test_e2e_multi_department_project(client):
    r = client.post("/api/projects", json={"name": "Campaña Lanzarote",
                                           "objective": "Investiga los restaurantes de Lanzarote y crea una campaña para captar 50."})
    pid = r.json()["id"]
    p = wait_for(lambda: (lambda x: x if x["report"] else None)(client.get(f"/api/projects/{pid}").json()), timeout=40)
    deps = {t["department"] for t in p["tasks"] if t["kind"] == "WORK"}
    assert {"RESEARCH", "MARKETING"} <= deps
    types = {m["type"] for m in p["messages"]}
    assert "DELEGATION" in types and "RESULT" in types
    mk = next(t for t in p["tasks"] if t["department"] == "MARKETING")
    assert "Basado en el resultado recibido" in task(client, mk["id"])["deliverable"]
    assert "Informe final" in p["report"]
    assert p["memories"], "debe guardar memoria de proyecto"


# --- Delegación real con petición de ayuda ---
def test_help_request_delegation(client):
    tid = client.post("/api/tasks", json={"title": "Plan con ayuda de investigación", "department": "MARKETING"}).json()["id"]
    t = wait_for(lambda: (lambda x: x if x["status"] == "COMPLETED" else None)(task(client, tid)), timeout=30)
    assert t["children"] and t["children"][0]["department"] == "RESEARCH"
    assert any(m["type"] == "REQUEST" for m in t["messages"]) and any(m["type"] == "RESPONSE" for m in t["messages"])


# --- E2E 3: chat interno ---
def test_e2e_chat_department_and_ceo(client):
    r = client.post("/api/chat/company", json={"text": "@Soporte prepara una guía de primeros pasos"}).json()
    assert r["mode"] == "department" and r["department"] == "SUPPORT"
    wait_for(lambda: any("completada" in m["content"] for m in client.get("/api/chat/company").json()), timeout=25)
    r2 = client.post("/api/chat/company", json={"text": "@CEO dame el estado de la empresa"}).json()
    assert r2["mode"] == "orchestrator"
    wait_for(lambda: any("Estado real" in m["content"] for m in client.get("/api/chat/company").json()), timeout=25)


def test_direct_agent_chat(client):
    client.post("/api/chat/agent:sales_manager", json={"text": "Hola Sofía"})
    wait_for(lambda: any(m["author"] == "sales_manager" for m in client.get("/api/chat/agent:sales_manager").json()))


# --- E2E 4: transferencia de llamada con contexto ---
def test_e2e_call_transfer(client):
    c = client.post("/api/phone/calls", json={"extension": "100"}).json()
    cid = c["id"]
    r = client.post(f"/api/phone/calls/{cid}/say", json={"text": "Hola, llamo por una factura de octubre"}).json()
    assert r["transferred"] is True and r["extension"] == "700"
    assert r["context"] and "factura" in r["context"]
    assert "Ya me han pasado tu consulta" in r["transcript"][-1]["text"]
    client.post(f"/api/phone/calls/{cid}/end")
    calls = client.get("/api/phone/calls").json()
    done = next(x for x in calls if x["id"] == cid)
    assert done["status"] == "ENDED" and len(done["transcript"]) >= 4 and done["transfers"]


def test_call_unavailable_department_takes_message(client):
    from app import engine
    engine.pause_department("MARKETING", True)
    try:
        cid = client.post("/api/phone/calls", json={"extension": "100"}).json()["id"]
        r = client.post(f"/api/phone/calls/{cid}/say", json={"text": "Necesito hablar con marketing para una campaña"}).json()
        assert r["transferred"] is False and r["extension"] == "100" and not r["transfers"]
        assert r["task_id"] and "no está disponible" in r["reply"] and "devolverán la llamada" in r["reply"]
        cbs = client.get("/api/callbacks").json()
        cbs = cbs.get("callbacks", cbs) if isinstance(cbs, dict) else cbs
        assert any(cb["call_id"] == cid and cb["department"] == "MARKETING" for cb in cbs)
        client.post(f"/api/phone/calls/{cid}/end")
    finally:
        engine.pause_department("MARKETING", False)


# --- E2E 5: fallo, reintentos y escalado ---
def test_e2e_failure_recovery(client):
    tid = client.post("/api/tasks", json={"title": "Tarea que falla siempre", "department": "FINANCE"}).json()["id"]
    t = wait_for(lambda: (lambda x: x if x["status"] == "FAILED" else None)(task(client, tid)), timeout=30)
    assert t["attempts"] >= 3
    assert any(m["type"] == "BLOCKER" for m in t["messages"])
    tid2 = client.post("/api/tasks", json={"title": "Entregable corto", "department": "ADMIN"}).json()["id"]
    t2 = wait_for(lambda: (lambda x: x if x["status"] == "FAILED" else None)(task(client, tid2)), timeout=30)
    assert "verificación" in (t2["failure"] or "") or t2["review"]
    assert client.post(f"/api/tasks/{tid2}/retry").json()["status"] == "PENDING"


# --- Aprobación humana ---
def test_approval_flow(client):
    tid = client.post("/api/tasks", json={"title": "Publicar post en Instagram", "department": "MARKETING"}).json()["id"]
    wait_for(lambda: task(client, tid)["status"] == "APPROVAL_REQUIRED")
    assert client.get("/api/security").json()["approvals"]
    t = client.post(f"/api/tasks/{tid}/approve", json={"feedback": "ok"}).json()
    assert t["status"] == "COMPLETED" and t["approval_status"] == "APPROVED"


# --- E2E 7: seguridad de herramientas ---
def test_security_forbidden_tools(client):
    body = {"name": "Intruso", "department": "SALES", "position": "Test", "role": "Intenta pagar facturas", "tools": ["pagar"]}
    assert client.post("/api/agents", json=body).status_code == 403
    from app import agents
    a = agents.get("copywriter")
    assert agents.check_tool(a, "pagar") == "deny"
    assert agents.check_tool(agents.get("social_media"), "publicar_externo") == "approval"
    assert agents.check_tool(a, "buscar_conocimiento") == "allow"


def test_agent_crud(client):
    body = {"name": "Nora", "department": "RESEARCH", "position": "Analista junior", "role": "Apoya al equipo de investigación"}
    a = client.post("/api/agents", json=body).json()
    assert a["config_version"] == 1
    body["role"] = "Apoya al equipo con análisis de datos"
    upd = client.put(f"/api/agents/{a['id']}", json=body).json()
    assert upd["config_version"] == 2
    cl = client.post(f"/api/agents/{a['id']}/clone").json()
    assert cl["id"] != a["id"]
    assert client.post(f"/api/agents/{a['id']}/pause").json()["paused"] == 1
    assert client.post(f"/api/agents/{a['id']}/resume").json()["paused"] == 0
    assert client.delete(f"/api/agents/{cl['id']}").status_code == 400
    assert client.delete(f"/api/agents/{cl['id']}?confirm=BORRAR").status_code == 200
    assert client.delete("/api/agents/ceo?confirm=BORRAR").status_code == 403


# --- Conocimiento con fuentes ---
def test_knowledge_and_sources(client):
    d = client.post("/api/knowledge/text", json={"title": "Política de reservas", "department": "ALL",
                                                 "text": "Las reservas se pueden cambiar hasta 24 horas antes sin coste. Cancelación gratuita."}).json()
    assert d["chunks"] >= 1
    assert client.get("/api/knowledge/search", params={"q": "cambiar reservas"}).json()[0]["title"] == "Política de reservas"
    tid = client.post("/api/tasks", json={"title": "Explicar cómo cambiar una reserva", "department": "SUPPORT"}).json()["id"]
    t = wait_for(lambda: (lambda x: x if x["status"] == "COMPLETED" else None)(task(client, tid)), timeout=25)
    assert "Política de reservas" in t["deliverable"]


# --- Memoria ---
def test_memory_conflicts(client):
    m1 = client.post("/api/memory", json={"scope": "company", "content": "El horario de atención es de 9 a 18 horas de lunes a viernes"}).json()
    m2 = client.post("/api/memory", json={"scope": "company", "content": "El horario de atención es de 10 a 19 horas de lunes a viernes"}).json()
    assert m2["conflict_with"] == m1["id"]
    ids = [m["id"] for m in client.get("/api/memory?scope=company").json()]
    assert m2["id"] in ids and m1["id"] not in ids
    assert client.delete(f"/api/memory/{m2['id']}").status_code == 200


# --- Parada de emergencia ---
def test_emergency_stop(client):
    client.post("/api/security/emergency", json={"on": True})
    tid = client.post("/api/tasks", json={"title": "No debe ejecutarse aún", "department": "HR"}).json()["id"]
    import time
    time.sleep(2.5)
    assert task(client, tid)["status"] in ("ASSIGNED", "PENDING")
    assert client.post("/api/phone/calls", json={"extension": "100"}).status_code == 400
    assert client.post("/api/automations/daily_report/run").status_code == 400
    client.post("/api/security/emergency", json={"on": False})
    wait_for(lambda: task(client, tid)["status"] == "COMPLETED", timeout=25)


# --- Automatizaciones, copias, analítica, IA de formularios ---
def test_automation_backup_restore(client):
    r = client.post("/api/automations/daily_report/run").json()
    assert r["runs"] >= 1 and r["last_result"].startswith("Creada IC-")
    b = client.post("/api/backups").json()
    assert b["size_mb"] >= 0
    assert client.post("/api/backups/restore", json={"name": b["name"], "confirm": "no"}).status_code == 403
    assert client.post("/api/backups/restore", json={"name": b["name"], "confirm": "RESTAURAR"}).status_code == 200
    assert client.get("/api/bootstrap").json()["agents"]


def test_analytics_and_fill(client):
    a = client.get("/api/analytics").json()
    assert a["api_cost_eur"] == 0 and a["departments"]
    f = client.post("/api/ai/fill", json={"form": "task", "fields": ["title", "expected"]}).json()
    assert f["title"] and isinstance(f["expected"], list)
    assert client.get("/api/system").json()["services"]["database"]


# --- E2E 6: persistencia tras reinicio ---
def test_e2e_persistence_restart(client):
    from app import db, engine
    n_tasks = db.scalar("SELECT COUNT(*) FROM tasks")
    n_mem = db.scalar("SELECT COUNT(*) FROM memories")
    db.close()
    db.connect()
    engine.recover_on_start()
    assert db.scalar("SELECT COUNT(*) FROM tasks") == n_tasks
    assert db.scalar("SELECT COUNT(*) FROM memories") == n_mem
    assert db.scalar("SELECT COUNT(*) FROM projects") >= 1
    assert db.scalar("SELECT COUNT(*) FROM agents") >= 48
