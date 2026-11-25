"""Liberar espacio y trasladar los datos al disco externo. Solo toca archivos propios de la app (datos, copias, temporales ico_*).
Nunca borra ninguna base de datos de la carpeta de datos, el token ni el conocimiento. Toda limpieza es vista previa -> confirmar."""
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from . import config, db, system

PTR = config.ROOT / ".data_location"
PROTECTED = {"owner.token", "office.pid"}  # además: toda base de datos (.db/-wal/-shm) que viva en la carpeta de datos
CATS = {"recordings": "Grabaciones de llamadas antiguas", "transcripts": "Transcripciones de llamadas antiguas", "logs": "Registros (logs) antiguos",
        "backups": "Copias de seguridad antiguas (se conservan las 5 últimas)", "snapshots": "Instantáneas viejas de bases de datos (.antes_*)",
        "exports": "Exportaciones antiguas", "temp": "Temporales de pruebas (ico_*)", "events": "Eventos antiguos de la base de datos (+ compactar)"}


def _size(p: Path) -> int:
    try:
        if p.is_file():
            return p.stat().st_size
        return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
    except OSError:
        return 0


def _safe(p: Path) -> bool:
    """Solo dentro de datos, copias o temporales ico_*; nunca protegidos."""
    try:
        r = p.resolve()
    except OSError:
        return False
    if r.name in PROTECTED or (r.parent == config.DATA_DIR.resolve() and r.name.endswith((".db", ".db-wal", ".db-shm"))):
        return False
    roots = [config.DATA_DIR.resolve(), system.backup_dir().resolve(), config.BACKUP_DIR.resolve()]
    if any(str(r).startswith(str(x) + os.sep) for x in roots):
        return r.name not in PROTECTED and "knowledge" not in r.parts
    tmp = Path(tempfile.gettempdir()).resolve()
    return str(r).startswith(str(tmp) + os.sep) and r.name.startswith(("ico_", "ico-"))


def _candidates(cat: str, days: int) -> List[Path]:
    cut = time.time() - days * 86400
    old = lambda p: p.stat().st_mtime < cut
    if cat == "recordings":
        return [f for f in config.RECORDINGS_DIR.glob("*") if f.is_file() and old(f)]
    if cat == "transcripts":
        return [f for f in config.CALLS_DIR.glob("*.txt") if old(f)]
    if cat == "logs":
        return [f for f in config.LOG_DIR.glob("*") if f.is_file() and f.stat().st_mtime < time.time() - 86400 and old(f)]
    if cat == "backups":
        files = sorted({*system.backup_dir().glob("office_*.db"), *config.BACKUP_DIR.glob("office_*.db")}, key=lambda f: f.stat().st_mtime, reverse=True)[5:]
        return [x for f in files for x in (f, Path(str(f) + ".json")) if x.exists()]
    if cat == "snapshots":
        return [f for f in config.DATA_DIR.glob("*.antes_*") if f.is_file()]
    if cat == "exports":
        return [f for f in (config.DATA_DIR / "exports").glob("*") if old(f)]
    if cat == "temp":
        t = Path(tempfile.gettempdir())
        return [d for d in t.glob("ico_*") if d.is_dir() and d.stat().st_mtime < time.time() - 3600]
    return []


def volumes() -> List[Dict[str, Any]]:
    out = []
    v = Path("/Volumes")
    if v.exists():
        for d in sorted(v.iterdir()):
            try:
                if d.is_symlink() or not d.is_dir():  # «Macintosh HD» es un enlace al disco interno
                    continue
                u = shutil.disk_usage(str(d))
                out.append({"name": d.name, "path": str(d), "free_gb": round(u.free / 1e9, 1), "total_gb": round(u.total / 1e9, 1), "writable": os.access(d, os.W_OK)})
            except OSError:
                pass
    return out


def location() -> Dict[str, Any]:
    ext = str(config.DATA_DIR).startswith("/Volumes/")
    return {"data_dir": str(config.DATA_DIR), "external": ext, "pointer": PTR.read_text().strip() if PTR.exists() else None,
            "fallback": getattr(config, "DATA_FALLBACK", None)}


def scan(days: int = 30) -> Dict[str, Any]:
    du = shutil.disk_usage(str(config.DATA_DIR))
    cats = []
    for k, label in CATS.items():
        if k == "events":
            n = db.scalar("SELECT COUNT(*) FROM events WHERE ts<?", (time.time() - 90 * 86400,)) or 0
            cats.append({"id": k, "label": label, "items": n, "bytes": 0, "note": "Más de 90 días; después se compacta la base."})
            continue
        fs = [f for f in _candidates(k, days) if _safe(f)]
        cats.append({"id": k, "label": label, "items": len(fs), "bytes": sum(_size(f) for f in fs)})
    return {"disk_free_gb": round(du.free / 1e9, 1), "disk_total_gb": round(du.total / 1e9, 1), "data_mb": round(_size(config.DATA_DIR) / 1e6, 1),
            "categories": cats, "volumes": volumes(), "location": location(), "days": days,
            "note": "Los modelos de IA (Ollama) ocupan gigas y no se mueven desde aquí: bórralos en Modelos IA si no los usas."}


def clean(ids: List[str], days: int = 30) -> Dict[str, Any]:
    if days < 1:
        raise ValueError("días inválidos")
    freed, removed, skipped = 0, 0, 0
    for k in ids:
        if k not in CATS:
            raise ValueError(f"categoría desconocida: {k}")
        if k == "events":
            r = db.execute("DELETE FROM events WHERE ts<?", (time.time() - 90 * 86400,))
            removed += r.rowcount if getattr(r, "rowcount", 0) and r.rowcount > 0 else 0
            continue
        for f in _candidates(k, days):
            if not _safe(f):
                skipped += 1
                continue
            sz = _size(f)
            try:
                shutil.rmtree(f) if f.is_dir() else f.unlink()
                freed += sz
                removed += 1
            except OSError:
                skipped += 1
    if "events" in ids:  # compactar la base de datos (no puede ir dentro de una transacción)
        try:
            c = sqlite3.connect(str(config.DB_PATH), timeout=20, isolation_level=None)
            before = config.DB_PATH.stat().st_size
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            c.execute("VACUUM")
            c.close()
            freed += max(0, before - config.DB_PATH.stat().st_size)
        except sqlite3.Error:
            skipped += 1
    return {"removed": removed, "skipped": skipped, "freed_mb": round(freed / 1e6, 1)}


# ------------------------------------------------------------------ traslado al disco externo
JOB: Dict[str, Any] = {"state": "idle", "detail": "", "done": 0, "total": 0, "error": None}


def _copy(dest: Path) -> None:
    src = config.DATA_DIR
    files = [f for f in src.rglob("*") if f.is_file() and not f.name.endswith(("-wal", "-shm", ".pid"))]
    JOB.update(total=len(files), done=0)
    for f in files:
        rel = f.relative_to(src)
        t = dest / rel
        t.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix == ".db":  # copia coherente de SQLite aunque la app esté usando la base
            a = sqlite3.connect(str(f))
            b = sqlite3.connect(str(t))
            a.backup(b)
            ok = b.execute("PRAGMA integrity_check").fetchone()[0]
            a.close()
            b.close()
            if ok != "ok":
                raise RuntimeError(f"La copia de {rel} no pasó la comprobación de integridad")
        else:
            shutil.copy2(f, t)
        JOB["done"] += 1
        JOB["detail"] = str(rel)


def migrate(volume_path: str) -> Dict[str, Any]:
    if JOB["state"] == "running":
        raise ValueError("Ya hay un traslado en curso")
    v = next((x for x in volumes() if x["path"] == volume_path), None)
    if not v or not v["writable"]:
        raise ValueError("Disco no disponible o sin permiso de escritura")
    need = _size(config.DATA_DIR)
    if v["free_gb"] * 1e9 < need * 1.5 + 1e9:
        raise ValueError("No hay espacio suficiente en ese disco")
    dest = Path(volume_path) / "IslandCrew" / "AI_OFFICE_DATA"
    if dest.resolve() == config.DATA_DIR.resolve():
        raise ValueError("Los datos ya están en ese disco")

    def run() -> None:
        try:
            JOB.update(state="running", error=None, detail="Copiando…")
            dest.mkdir(parents=True, exist_ok=True)
            _copy(dest)
            if not (dest / "office.db").exists():
                raise RuntimeError("Falta office.db en el destino")
            PTR.write_text(str(dest), encoding="utf-8")  # a partir del próximo arranque se usa el disco externo
            JOB.update(state="done", detail=f"Copiado a {dest}. Reinicia la app para trabajar desde allí.")
        except Exception as e:  # noqa: BLE001
            JOB.update(state="error", error=str(e))
    threading.Thread(target=run, daemon=True).start()
    return {"started": True, "dest": str(dest)}


def back_to_internal() -> Dict[str, Any]:
    if PTR.exists():
        PTR.unlink()
    return {"ok": True, "note": "En el próximo arranque se usarán los datos de la carpeta interna (la copia externa no se borra)."}
