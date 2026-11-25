"""Centralita real: Asterisk en un contenedor Linux (Colima + Docker, gratuitos) controlado desde la oficina.

- Asterisk corre en una VM ligera de Colima (macOS no tiene soporte nativo fiable de Asterisk).
- Los softphones del Mac se registran en la IP de la VM (red vzNAT, sin reenvío de puertos UDP).
- Asterisk habla con la oficina en 192.168.5.2 (el 127.0.0.1 del Mac visto desde la VM):
  * HTTP  :8765  → /api/pbx/* (registro de llamada, enrutado, siguiente destino, colgado)
  * TCP   :9092  → AudioSocket (audio de la llamada en tiempo real hacia la IA)
Nada de este módulo inventa estados: si Asterisk no responde, se informa DESCONECTADA.
"""
import asyncio
import json
import os
import re
import secrets
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import agents, brand, config, db, events

CONF_DIR = config.PBX_DIR / "conf"
SOUNDS_DIR = config.PBX_DIR / "sounds"
VOICEMAIL_DIR = config.PBX_DIR / "voicemail"
IMAGE = "ico-asterisk:1"
DOCKERFILE_DIR = config.ROOT / "infrastructure" / "asterisk"
_status_cache: Dict[str, Any] = {"ts": 0.0, "data": None}
_op_lock = asyncio.Lock()
DEFAULT_ACCOUNTS = [("1001", "Tu Mac (Linphone)", True), ("1002", "Segundo teléfono / pruebas", False), ("1003", "Puesto humano extra", False)]

for d in (CONF_DIR, SOUNDS_DIR, VOICEMAIL_DIR):
    d.mkdir(parents=True, exist_ok=True)


# ---------------- Binarios ----------------
def _bin(name: str) -> Optional[str]:
    for c in (shutil.which(name), f"/opt/homebrew/bin/{name}", f"/usr/local/bin/{name}"):
        if c and os.path.exists(c):
            return c
    return None


def installed() -> Dict[str, bool]:
    return {"colima": bool(_bin("colima")), "docker": bool(_bin("docker")), "dockerfile": (DOCKERFILE_DIR / "Dockerfile").exists()}


async def _run(args: List[str], timeout: float = 15, env: Optional[Dict[str, str]] = None) -> Tuple[int, str]:
    try:
        p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                                 env={**os.environ, **(env or {})})
        out, _ = await asyncio.wait_for(p.communicate(), timeout=timeout)
        return p.returncode or 0, out.decode("utf-8", "replace")
    except asyncio.TimeoutError:
        try:
            p.kill()
        except Exception:  # noqa: BLE001
            pass
        return 124, "tiempo agotado"
    except FileNotFoundError as e:
        return 127, str(e)


def _docker_args() -> List[str]:
    return [_bin("docker") or "docker", "--context", f"colima-{config.COLIMA_PROFILE}"]


async def rx(cmd: str, timeout: float = 6) -> Tuple[bool, str]:
    """Ejecuta un comando de la consola de Asterisk dentro del contenedor."""
    code, out = await _run(_docker_args() + ["exec", config.PBX_CONTAINER, "asterisk", "-rx", cmd], timeout=timeout)
    return code == 0 and "Unable to connect" not in out, out


async def vm_ip() -> Optional[str]:
    code, out = await _run([_bin("colima") or "colima", "ls", "-p", config.COLIMA_PROFILE, "-j"], timeout=8)
    if code != 0:
        return None
    for line in out.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("status") == "Running":
            return d.get("address") or None
    return None


# ---------------- Cuentas SIP (softphones) ----------------
def seed_accounts() -> None:
    if db.scalar("SELECT COUNT(*) FROM sip_accounts"):
        return
    for user, label, owner in DEFAULT_ACCOUNTS:
        db.execute("INSERT INTO sip_accounts(username,label,password,departments,is_owner,created_at) VALUES(?,?,?,?,?,?)",
                   (user, label, secrets.token_urlsafe(12), "[]", 1 if owner else 0, time.time()))


def accounts() -> List[Dict[str, Any]]:
    rows = db.query("SELECT * FROM sip_accounts ORDER BY username")
    for r in rows:
        r["departments"] = db.jload(r["departments"], [])
    return rows


def owner_extension() -> str:
    r = db.one("SELECT username FROM sip_accounts WHERE is_owner=1 ORDER BY username LIMIT 1")
    return r["username"] if r else "1001"


def save_account(username: str, label: str, departments: List[str], is_owner: bool = False) -> Dict[str, Any]:
    if not re.fullmatch(r"10\d\d", username):
        raise ValueError("Las cuentas de softphone usan números 1000-1099")
    bad = [d for d in departments if not agents.department(d)]
    if bad:
        raise ValueError(f"Departamentos desconocidos: {bad}")
    if is_owner:
        db.execute("UPDATE sip_accounts SET is_owner=0")
    ex = db.one("SELECT * FROM sip_accounts WHERE username=?", (username,))
    if ex:
        db.execute("UPDATE sip_accounts SET label=?, departments=?, is_owner=? WHERE username=?",
                   (label, db.jdump(departments), 1 if is_owner else ex["is_owner"], username))
    else:
        db.execute("INSERT INTO sip_accounts(username,label,password,departments,is_owner,created_at) VALUES(?,?,?,?,?,?)",
                   (username, label, secrets.token_urlsafe(12), db.jdump(departments), 1 if is_owner else 0, time.time()))
    events.emit("pbx.account_saved", actor="owner", details={"user": username, "departments": departments})
    return next(a for a in accounts() if a["username"] == username)


def delete_account(username: str) -> None:
    if username == owner_extension():
        raise ValueError("No puedes borrar la cuenta del propietario; marca otra como propietario antes")
    db.execute("DELETE FROM sip_accounts WHERE username=?", (username,))
    events.emit("pbx.account_deleted", actor="owner", details={"user": username})


def reset_password(username: str) -> str:
    pw = secrets.token_urlsafe(12)
    db.execute("UPDATE sip_accounts SET password=? WHERE username=?", (pw, username))
    events.emit("pbx.password_reset", actor="owner", details={"user": username})
    return pw


# ---------------- Configuración generada ----------------
def write_config(token: str) -> None:
    host = config.PBX_HOST_FROM_VM
    (CONF_DIR / "globals.conf").write_text(
        f"ICO_API=http://{host}:{config.PORT}\nICO_TOKEN={token}\nICO_AS={host}:{config.AUDIOSOCKET_PORT}\n"
        f"ICO_OWNER={owner_extension()}\nICO_RECDIR=/var/spool/asterisk/monitor/ico\n", encoding="utf-8")
    ep = []
    for a in accounts():
        u = a["username"]
        ep.append(f"[{u}](ico-endpoint)\nauth={u}\naors={u}\ncallerid=\"{a['label'][:30]}\" <{u}>\nmailboxes={u}@ico\n\n"
                  f"[{u}]\ntype=auth\nauth_type=userpass\nusername={u}\npassword={a['password']}\n\n"
                  f"[{u}]\ntype=aor\nmax_contacts=2\nremove_existing=yes\nqualify_frequency=30\n")
    (CONF_DIR / "pjsip_accounts.conf").write_text("\n".join(ep), encoding="utf-8")
    q = []
    for d in agents.departments():
        members = [a["username"] for a in accounts() if d["code"] in a["departments"]]
        q.append(f"[dept-{d['extension']}](ico-queue)\n" + "".join(f"member => PJSIP/{m}\n" for m in members))
    (CONF_DIR / "queues_ico.conf").write_text("\n".join(q), encoding="utf-8")
    vm = [f"{a['username']} => {secrets.randbelow(9000) + 1000},{a['label'][:30]}" for a in accounts()]
    (CONF_DIR / "voicemail_ico.conf").write_text("\n".join(vm) + "\n", encoding="utf-8")


async def reload_config(token: str) -> str:
    write_config(token)
    outs = []
    for cmd in ("module reload res_pjsip.so", "dialplan reload", "queue reload all", "module reload app_voicemail.so"):
        ok, out = await rx(cmd)
        outs.append(f"{cmd}: {'ok' if ok else out.strip()[:80]}")
    _status_cache["ts"] = 0
    events.emit("pbx.reloaded", actor="owner", details="; ".join(outs))
    return "\n".join(outs)


def ensure_sounds() -> List[str]:
    """Genera las locuciones fijas con las voces de macOS (8 kHz, para Asterisk)."""
    from . import voice
    texts = {
        "espera": "Todos nuestros asistentes están atendiendo otras llamadas. Por favor, no cuelgues: te atenderemos enseguida.",
        "fuera_servicio": brand.t("Hola, has llamado a Island Crew. Nuestro asistente no está disponible en este momento. Deja tu mensaje después de la señal y te devolveremos la llamada."),
        "test_hola": "Hola, buenas tardes. Quería información sobre vuestros servicios de marketing para restaurantes.",
        "test_ventas": "Hola. Quiero hablar con el departamento de ventas, por favor, para pedir un presupuesto.",
        "test_marketing": "Hola. Necesito hablar con marketing para una campaña en Lanzarote.",
        "test_factura": "Hola. Llamo por una factura del mes pasado que no me cuadra.",
    }
    made = []
    if not voice.tts_available():
        return made
    for name, text in texts.items():
        p = SOUNDS_DIR / f"{name}.wav"
        if not p.exists():
            voice.synth_wav(text, p, rate=8000, lang="es")
            made.append(name)
    return made


# ---------------- Arranque / parada ----------------
async def start(token: str) -> Dict[str, Any]:
    if os.environ.get("ICO_DATA_DIR") and not os.environ.get("ICO_ALLOW_PBX"):
        # pruebas / datos temporales: NUNCA recrear el contenedor real de Asterisk (lo dejaba apuntando a una carpeta temporal)
        raise RuntimeError("Centralita real bloqueada con ICO_DATA_DIR temporal (pruebas)")
    async with _op_lock:
        inst = installed()
        if not (inst["colima"] and inst["docker"]):
            raise RuntimeError("Colima/Docker no instalados. Ejecuta scripts/install_telephony.sh")
        events.emit("pbx.starting", details="Arrancando la máquina virtual de la centralita")
        code, out = await _run([_bin("colima"), "status", "-p", config.COLIMA_PROFILE], timeout=10)
        if code != 0:
            code, out = await _run([_bin("colima"), "start", "-p", config.COLIMA_PROFILE, "--vm-type", "vz", "--network-address",
                                    "--cpu", "2", "--memory", "2", "--disk", "6", "--mount", f"{config.ROOT}:w"], timeout=400)
            if code != 0:
                raise RuntimeError("No arranca Colima: " + out[-400:])
        code, _ = await _run(_docker_args() + ["image", "inspect", IMAGE], timeout=20)
        if code != 0:
            events.emit("pbx.building", details="Construyendo la imagen de Asterisk (solo la primera vez)")
            code, out = await _run(_docker_args() + ["build", "-t", IMAGE, str(DOCKERFILE_DIR)], timeout=900)
            if code != 0:
                raise RuntimeError("No se pudo construir Asterisk: " + out[-600:])
        ensure_sounds()
        write_config(token)
        await _run(_docker_args() + ["rm", "-f", config.PBX_CONTAINER], timeout=30)
        args = _docker_args() + [
            "run", "-d", "--name", config.PBX_CONTAINER, "--restart", "unless-stopped", "--network", "host",
            "--add-host", f"host.lima.internal:{config.PBX_HOST_FROM_VM}",
            "-v", f"{CONF_DIR}:/etc/asterisk/ico:ro",
            "-v", f"{DOCKERFILE_DIR / 'conf' / 'extensions.conf'}:/etc/asterisk/extensions.conf:ro",
            "-v", f"{SOUNDS_DIR}:/var/lib/asterisk/sounds/ico:ro",
            "-v", f"{config.RECORDINGS_DIR}:/var/spool/asterisk/monitor/ico",
            "-v", f"{VOICEMAIL_DIR}:/var/spool/asterisk/voicemail",
            IMAGE]
        code, out = await _run(args, timeout=60)
        if code != 0:
            raise RuntimeError("No arranca el contenedor de Asterisk: " + out[-400:])
        for _ in range(30):
            ok, _o = await rx("core show uptime")
            if ok:
                break
            await asyncio.sleep(1)
        _status_cache["ts"] = 0
        st = await status(force=True)
        events.emit("pbx.started", details={"ip": st.get("vm_ip"), "asterisk": st.get("asterisk_version")},
                    outcome="ok" if st["state"] == "CONNECTED" else "error")
        return st


async def stop() -> Dict[str, Any]:
    async with _op_lock:
        await _run(_docker_args() + ["stop", "-t", "5", config.PBX_CONTAINER], timeout=40)
        await _run([_bin("colima") or "colima", "stop", "-p", config.COLIMA_PROFILE], timeout=120)
        _status_cache["ts"] = 0
        events.emit("pbx.stopped", actor="owner", outcome="ok")
        return await status(force=True)


async def restart_asterisk() -> Dict[str, Any]:
    await _run(_docker_args() + ["restart", config.PBX_CONTAINER], timeout=60)
    for _ in range(30):
        if (await rx("core show uptime"))[0]:
            break
        await asyncio.sleep(1)
    _status_cache["ts"] = 0
    events.emit("pbx.restarted", actor="owner")
    return await status(force=True)


# ---------------- Estado real ----------------
CONTACT_RE = re.compile(r"Contact:\s+(\S+?)/(\S+)\s+\S+\s+(\w+)\s+(\S+)")


def parse_contacts(out: str) -> Dict[str, Dict[str, Any]]:
    res: Dict[str, Dict[str, Any]] = {}
    for line in out.splitlines():
        m = CONTACT_RE.search(line)
        if m and not m.group(1).startswith("<"):
            rtt = None
            try:
                v = float(m.group(4))
                rtt = None if v != v else v  # «nan» cuando no responde
            except ValueError:
                pass
            res[m.group(1)] = {"contact": m.group(2), "state": m.group(3), "rtt_ms": rtt}
    return res


def parse_channels(out: str) -> List[Dict[str, Any]]:
    rows = []
    for line in out.splitlines():
        p = line.split("!")
        if len(p) >= 12 and "/" in p[0]:
            rows.append({"channel": p[0], "context": p[1], "exten": p[2], "state": p[4], "app": p[5], "data": p[6][:80],
                         "callerid": p[7], "duration_s": int(p[11]) if p[11].isdigit() else None,
                         "uniqueid": p[13] if len(p) > 13 else None})
    return rows


def parse_queues(out: str) -> List[Dict[str, Any]]:
    queues, cur, section = [], None, None
    for line in out.splitlines():
        m = re.match(r"^(\S+) has (\d+) calls?", line)
        if m:
            cur = {"name": m.group(1), "waiting": int(m.group(2)), "members": [], "callers": []}
            queues.append(cur)
            section = None
            continue
        s = line.strip()
        if not cur:
            continue
        if s.startswith("Members"):
            section = "m"
        elif s.startswith("Callers") or s.startswith("No Callers"):
            section = "c" if s.startswith("Callers") else None
        elif section == "m" and s.startswith("PJSIP/"):
            st = re.findall(r"\(([^)]*)\)", s)
            cur["members"].append({"iface": s.split()[0], "state": st[-1] if st else "?"})
        elif section == "c" and re.match(r"^\d+\.", s):
            w = re.search(r"wait: (\d+):(\d+)", s)
            cur["callers"].append({"channel": s.split()[1], "wait_s": int(w.group(1)) * 60 + int(w.group(2)) if w else None})
    return queues


async def status(force: bool = False) -> Dict[str, Any]:
    if not force and _status_cache["data"] and time.time() - _status_cache["ts"] < 3:
        return _status_cache["data"]
    inst = installed()
    data: Dict[str, Any] = {"installed": inst, "state": "NOT_INSTALLED", "vm_ip": None, "asterisk_version": None,
                            "uptime": None, "audiosocket": False, "office_link": None, "endpoints": [], "channels": [], "queues": [], "error": None,
                            "checked_at": time.time()}
    if inst["colima"] and inst["docker"]:
        data["state"] = "DISCONNECTED"
        data["vm_ip"] = await vm_ip()
        ok, ver = await rx("core show version")
        if ok and "Asterisk" in ver:
            data["state"] = "CONNECTED"
            data["asterisk_version"] = ver.strip().split(" built")[0][:60]
            _, up = await rx("core show uptime seconds")
            m = re.search(r"System uptime:\s*(\d+)", up)
            data["uptime"] = int(m.group(1)) if m else None
            _, mods = await rx("module show like audiosocket")
            data["audiosocket"] = "app_audiosocket" in mods
            _, cts = await rx("pjsip show contacts")
            contacts = parse_contacts(cts)
            for a in accounts():
                c = contacts.get(a["username"])
                data["endpoints"].append({"username": a["username"], "label": a["label"], "registered": bool(c and c["state"] == "Avail"),
                                          "state": c["state"] if c else "Unavailable", "contact": c["contact"] if c else None,
                                          "rtt_ms": c["rtt_ms"] if c else None, "departments": a["departments"], "is_owner": a["is_owner"]})
            _, ch = await rx("core show channels concise")
            data["channels"] = parse_channels(ch)
            _, qs = await rx("queue show")
            data["queues"] = parse_queues(qs)
            code, out = await _run(_docker_args() + ["exec", config.PBX_CONTAINER, "wget", "-q", "-T", "2", "-O-",
                                                     f"http://{config.PBX_HOST_FROM_VM}:{config.PORT}/api/health"], timeout=6)
            data["office_link"] = code == 0 and '"ok":true' in out.replace(" ", "")
            if not data["office_link"]:
                data["error"] = (f"Asterisk no alcanza la oficina en {config.PBX_HOST_FROM_VM}:{config.PORT}. "
                                 "Revisa ICO_PBX_HOST_FROM_VM en .env (docs/TELEFONIA.md → Problemas).")
        else:
            data["error"] = "Asterisk no responde" if data["vm_ip"] else "La máquina virtual de la centralita está apagada"
    _status_cache.update(ts=time.time(), data=data)
    return data


def registered_users() -> List[str]:
    d = _status_cache.get("data") or {}
    return [e["username"] for e in d.get("endpoints", []) if e["registered"]]


# ---------------- Horario de atención humana ----------------
def within_hours(now: Optional[float] = None, spec: Optional[str] = None) -> bool:
    spec = spec or db.get_setting("human_hours") or "1-5 09:00-18:00"
    try:
        days, hours = spec.split()
        d0, d1 = (int(x) for x in days.split("-"))
        h0, h1 = hours.split("-")
        lt = time.localtime(now or time.time())
        cur = f"{lt.tm_hour:02d}:{lt.tm_min:02d}"
        return d0 <= lt.tm_wday + 1 <= d1 and h0 <= cur < h1
    except ValueError:
        return True


def route(ext: str) -> str:
    """AI | QUEUE | OWNER | HUMAN | MSG — decisión real según disponibilidad."""
    if ext in ("0", "owner"):
        return "OWNER"
    if db.one("SELECT id FROM staff WHERE sip_username=? AND enabled=1", (ext,)):
        return "HUMAN"  # transferencia de un agente IA a una persona configurada del equipo
    if db.setting_int("emergency_stop") or not db.setting_int("calls_enabled"):
        return "MSG"
    dep = db.one("SELECT * FROM departments WHERE extension=?", (ext,))
    if not dep:
        return "MSG"
    humans = [a["username"] for a in accounts() if dep["code"] in a["departments"]]
    if humans and within_hours() and any(u in registered_users() for u in humans):
        return "QUEUE"
    return "AI"
