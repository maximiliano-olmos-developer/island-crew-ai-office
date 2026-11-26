"""Lanzador de escritorio: un clic en el icono arranca la IA local, la oficina y abre su ventana propia.

Al cerrar la ventana se apaga la oficina de forma ordenada (salvo modo --sin-ventana).
"""
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.chdir(ROOT)

from app import config  # noqa: E402

PID = config.DATA_DIR / "office.pid"
LOG = config.LOG_DIR / "office.log"
URL = f"http://{config.HOST}:{config.PORT}"


def healthy() -> bool:
    try:
        with urllib.request.urlopen(URL + "/api/health", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def is_ours() -> bool:
    """¿El servidor que responde en el puerto es de ESTA copia? (su llave de acceso lo reconoce)"""
    try:
        from app.main import owner_token
        req = urllib.request.Request(URL + "/api/agents", headers={"x-owner-token": owner_token()})
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def alert(msg: str) -> None:
    """Aviso visible para quien no usa Terminal."""
    print(msg)
    try:
        if sys.platform == "darwin":
            subprocess.run(["osascript", "-e", f'display dialog "{msg}" with title "Island Crew IA Call Center" buttons {{"OK"}} with icon caution'],
                           timeout=120)
        elif sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "Island Crew IA Call Center", 0x30)
    except Exception:  # noqa: BLE001
        pass


def ollama_up() -> bool:
    try:
        with urllib.request.urlopen(config.OLLAMA_URL + "/api/version", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def start_ollama() -> None:
    if ollama_up():
        return
    exe = shutil.which("ollama")
    if not exe and sys.platform == "win32":
        for cand in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
                     r"C:\Program Files\Ollama\ollama.exe"):
            if os.path.exists(cand):
                exe = cand
    for cand in ("/Applications/Ollama.app/Contents/Resources/ollama", str(Path.home() / "Applications/Ollama.app/Contents/Resources/ollama"),
                 "/opt/homebrew/bin/ollama", "/usr/local/bin/ollama"):
        if not exe and os.path.exists(cand):
            exe = cand
    if not exe:
        print("Ollama no está instalado: la oficina arrancará y te avisará en «Modelos IA».")
        return
    env = dict(os.environ)
    if os.environ.get("OLLAMA_MODELS"):
        Path(os.environ["OLLAMA_MODELS"]).mkdir(parents=True, exist_ok=True)
    subprocess.Popen([exe, "serve"], stdout=open(config.LOG_DIR / "ollama.log", "a"), stderr=subprocess.STDOUT,
                     env=env, **({"creationflags": 0x08000000} if sys.platform == "win32" else {"start_new_session": True}))
    for _ in range(30):
        if ollama_up():
            return
        time.sleep(0.5)


def run_server() -> None:
    import uvicorn
    from app.main import app
    uvicorn.run(app, host=config.HOST, port=config.PORT, log_level="warning")


def kill_stale() -> None:
    """Si quedó un proceso anterior colgado (sin servidor), lo cierra para poder arrancar limpio."""
    try:
        old = int(PID.read_text().strip())
    except (FileNotFoundError, ValueError):
        return
    if old == os.getpid():
        return
    try:
        os.kill(old, getattr(signal, "SIGKILL", signal.SIGTERM))
        time.sleep(0.5)
    except (ProcessLookupError, PermissionError):
        pass


def main() -> None:
    headless = "--sin-ventana" in sys.argv
    already = healthy()
    if already and not is_ours():
        alert(f"El puerto {config.PORT} ya lo usa otra copia de Island Crew IA CALL CENTER SOFTWARE AND HARDWARE (u otro programa). "
              "Ciérrala antes de abrir esta, o abre solo una a la vez.")
        sys.exit(1)
    if not already:
        kill_stale()
    if not already:
        start_ollama()
        PID.write_text(str(os.getpid()))
        if headless:
            run_server()
            return
        threading.Thread(target=run_server, daemon=True).start()
        for _ in range(80):
            if healthy():
                break
            time.sleep(0.25)
    from app.main import owner_token
    url = f"{URL}/?t={owner_token()}"
    if headless:
        print(f"La oficina ya está en marcha en {URL}")
        return
    try:
        import webview
    except ImportError:
        import webbrowser
        print("pywebview no está instalado; se abre en el navegador. Ejecuta scripts/install.sh para tener ventana propia.")
        webbrowser.open(url)
        if not already:
            while True:
                time.sleep(3600)
        return
    # La ventana se ajusta a la pantalla real (en pantallas pequeñas o con texto ampliado no se sale por los lados)
    w, h = 1480, 940
    try:
        sc = webview.screens[0]
        w, h = min(w, int(sc.width) - 40), min(h, int(sc.height) - 70)
    except Exception:  # noqa: BLE001
        pass
    win = webview.create_window("Island Crew IA CALL CENTER SOFTWARE AND HARDWARE", url, width=max(w, 760), height=max(h, 520), min_size=(760, 520),
                                background_color="#0a0f1c")

    def on_closed() -> None:
        # Cierre inmediato y limpio: evita que el proceso se quede colgado al cerrar la ventana
        if not already:
            try:
                PID.unlink()
            except FileNotFoundError:
                pass
        os._exit(0)
    win.events.closed += on_closed
    webview.start()
    if not already:
        try:
            PID.unlink()
        except FileNotFoundError:
            pass
        os._exit(0) if sys.platform == "win32" else os.kill(os.getpid(), signal.SIGTERM)


if __name__ == "__main__":
    main()
