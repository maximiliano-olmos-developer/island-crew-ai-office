"""Monitor del sistema y copias de seguridad."""
import json
import os
import platform
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List

import psutil

from . import config, db, events

STARTED = time.time()


def backup_dir() -> Path:
    """Si hay un disco externo T5 conectado, las copias se guardan allí (el interno va justo)."""
    if config.BACKUP_DIR != config.DATA_DIR / "backups":
        return config.BACKUP_DIR
    vols = Path("/Volumes")
    if vols.exists():
        for v in vols.iterdir():
            if "T5" in v.name.upper() and os.access(v, os.W_OK):
                d = v / "IslandCrew" / "AI_OFFICE_backups"
                d.mkdir(parents=True, exist_ok=True)
                return d
    return config.BACKUP_DIR


def metrics() -> Dict[str, Any]:
    vm = psutil.virtual_memory()
    du = shutil.disk_usage(str(config.DATA_DIR))
    return {"cpu": psutil.cpu_percent(interval=None), "cpu_count": psutil.cpu_count(),
            "ram_used_gb": round((vm.total - vm.available) / 1e9, 2), "ram_total_gb": round(vm.total / 1e9, 2),
            "ram_percent": vm.percent, "disk_free_gb": round(du.free / 1e9, 1), "disk_total_gb": round(du.total / 1e9, 1),
            "disk_percent": round(du.used / du.total * 100, 1), "uptime_s": round(time.time() - STARTED),
            "platform": f"{platform.system()} {platform.release()} · {platform.machine()}",
            "python": platform.python_version(), "db_size_mb": round(config.DB_PATH.stat().st_size / 1e6, 2) if config.DB_PATH.exists() else 0}


def hardware() -> Dict[str, Any]:
    vm = psutil.virtual_memory()
    ram = vm.total / 1e9
    rec = "qwen2.5:3b" if ram < 24 else "qwen2.5:7b"
    return {"machine": platform.machine(), "ram_gb": round(ram, 1), "cpus": psutil.cpu_count(),
            "apple_silicon": platform.system() == "Darwin" and platform.machine() == "arm64",
            "recommended_model": rec,
            "advice": ("Con 16 GB de RAM usa un único modelo compartido de 3B y 2 trabajadores en paralelo."
                       if ram < 24 else "Puedes usar un modelo de 7B compartido.")}


def create_backup(label: str = "manual") -> Dict[str, Any]:
    d = backup_dir()
    name = time.strftime("office_%Y%m%d_%H%M%S") + f"_{label}.db"
    dest = d / name
    src = db.connect()
    with sqlite3.connect(str(dest)) as out:
        src.backup(out)
    # metadatos de conocimiento y entregables en el mismo directorio
    meta = {"created": time.time(), "label": label, "version": config.VERSION,
            "documents": db.scalar("SELECT COUNT(*) FROM documents"), "tasks": db.scalar("SELECT COUNT(*) FROM tasks")}
    (d / (name + ".json")).write_text(json.dumps(meta), encoding="utf-8")
    events.emit("backup.created", details={"file": str(dest), **meta}, outcome="ok")
    return {"file": str(dest), "name": name, "size_mb": round(dest.stat().st_size / 1e6, 2), **meta}


def list_backups() -> List[Dict[str, Any]]:
    out = []
    for d in {backup_dir(), config.BACKUP_DIR}:
        for f in sorted(d.glob("office_*.db"), reverse=True):
            out.append({"name": f.name, "file": str(f), "size_mb": round(f.stat().st_size / 1e6, 2), "created": f.stat().st_mtime})
    return sorted(out, key=lambda x: x["created"], reverse=True)


def restore_backup(name: str, confirm: str) -> Dict[str, Any]:
    if confirm != "RESTAURAR":
        raise PermissionError("Para restaurar escribe RESTAURAR (se sobrescribirán los datos actuales)")
    match = next((b for b in list_backups() if b["name"] == name), None)
    if not match or "/" in name:
        raise FileNotFoundError("Copia no encontrada")
    safety = create_backup("antes_de_restaurar")
    with sqlite3.connect(match["file"]) as src:
        src.backup(db.connect())
    events.emit("backup.restored", actor="owner", details={"from": name, "safety_copy": safety["name"]}, outcome="ok")
    return {"restored": name, "safety_copy": safety["name"]}


def export_data() -> Dict[str, Any]:
    tables = ["departments", "agents", "projects", "tasks", "messages", "memories", "documents", "calls", "automations", "settings"]
    return {"version": config.VERSION, "exported_at": time.time(), **{t: db.query(f"SELECT * FROM {t}") for t in tables}}
