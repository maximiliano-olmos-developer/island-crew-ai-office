"""Prueba E2E de interfaz: recorre todas las pantallas y crea una tarea desde la UI.
Uso: python3 tests/ui_check.py <url-con-token> [carpeta_capturas]"""
import sys
import time
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
SHOTS = sys.argv[2] if len(sys.argv) > 2 else None
VIEWS = ["sede", "oficina", "ceo", "orquestador", "agentes", "agentes/sales_manager", "departamentos", "departamentos/MARKETING",
         "tareas", "proyectos", "chat", "chat/agent:copywriter", "centralita", "kb", "memoria", "automatizaciones", "analitica",
         "monitor", "modelos", "seguridad", "registro", "copias", "ajustes"]
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1500, "height": 950})
    pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    pg.on("console", lambda m: m.type == "error" and errors.append(f"console: {m.text}"))
    pg.goto(URL)
    pg.wait_for_selector("#feed, .note, .err", timeout=10000)
    for v in VIEWS:
        pg.evaluate(f"location.hash = '{v}'")
        time.sleep(0.8)
        txt = pg.inner_text("#view")
        if "No se pudo cargar" in txt:
            errors.append(f"{v}: {txt[:200]}")
        if SHOTS:
            pg.screenshot(path=f"{SHOTS}/{v.replace('/', '_').replace(':', '_')}.png")
    # Centralita: todas las pestañas
    pg.evaluate("location.hash='centralita'"); time.sleep(1)
    for tab in ["agentesvoz", "ajustes", "devoluciones", "equipo", "extensiones", "llamadas", "panel", "pruebas", "softphones"]:
        pg.click(f"[data-cctab={tab}]"); time.sleep(0.9)
        txt = pg.inner_text("#view")
        if "No se pudo cargar" in txt:
            errors.append(f"centralita/{tab}: {txt[:200]}")
        if SHOTS:
            pg.screenshot(path=f"{SHOTS}/cc_{tab}.png")
    # E2E desde la interfaz: crear tarea
    pg.evaluate("location.hash='tareas'"); time.sleep(0.6)
    pg.evaluate("taskForm({department:'SALES'})")
    pg.fill("#tf [name=title]", "Preparar guion de llamada comercial")
    pg.click("#tf button.primary")
    pg.wait_for_selector(".modal[data-task]", timeout=5000)
    pg.wait_for_function("document.querySelector('.modal[data-task]') && document.querySelector('.modal[data-task]').innerText.includes('Completada')", timeout=20000)
    if SHOTS:
        pg.screenshot(path=f"{SHOTS}/task_done.png")
    pg.keyboard.press("Escape")
    # chat
    pg.evaluate("location.hash='chat'"); time.sleep(0.8)
    pg.fill("#cf textarea", "@Marketing ideas para Instagram")
    pg.keyboard.press("Enter")
    pg.wait_for_function("document.querySelector('#ml').innerText.includes('completada')", timeout=20000)
    # llamada
    pg.evaluate("location.hash='centralita'"); time.sleep(0.8)
    pg.evaluate("startCall('100','TEXT')"); time.sleep(1.2)
    pg.fill("#sayf input", "Tengo una duda con una factura")
    pg.click("#sayf button")
    pg.wait_for_function("document.querySelector('#callpanel').innerText.includes('700')", timeout=10000)
    if SHOTS:
        pg.screenshot(path=f"{SHOTS}/call.png")
    b.close()
print("ERRORES:", errors if errors else "ninguno")
sys.exit(1 if errors else 0)
