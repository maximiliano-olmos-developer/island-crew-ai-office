"""Configuración central. Todo se puede sobrescribir con variables de entorno o .env."""
import os
from pathlib import Path

VERSION = "1.1.0"
ROOT = Path(__file__).resolve().parents[2]


def _load_env_file() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env_file()

DATA_DIR = Path(os.environ.get("ICO_DATA_DIR", str(ROOT / "data")))
DB_PATH = Path(os.environ.get("ICO_DB_PATH", str(DATA_DIR / "office.db")))
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
DELIVERABLES_DIR = DATA_DIR / "deliverables"
CALLS_DIR = DATA_DIR / "calls"
LOG_DIR = DATA_DIR / "logs"
BACKUP_DIR = Path(os.environ.get("ICO_BACKUP_DIR", str(DATA_DIR / "backups")))

HOST = os.environ.get("ICO_HOST", "127.0.0.1")
PORT = int(os.environ.get("ICO_PORT", "8765"))

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.environ.get("ICO_DEFAULT_MODEL", "qwen2.5:3b")
RECOMMENDED_MODELS = [
    {"name": "qwen2.5:3b", "size_gb": 1.9, "ram_gb": 4, "note": "Recomendado para Mac mini M4 de 16 GB: rápido y multilingüe (ES/EN/DE)."},
    {"name": "llama3.2:3b", "size_gb": 2.0, "ram_gb": 4, "note": "Alternativa ligera, buena en inglés."},
    {"name": "qwen2.5:7b", "size_gb": 4.7, "ram_gb": 8, "note": "Más calidad; más lento. Úsalo si tienes espacio en el T5 EVO."},
]

# Límites anti-caos (editables desde Seguridad)
DEFAULTS = {
    "max_workers": "2",
    "max_delegation_depth": "2",
    "max_tasks_per_root": "12",
    "max_retries": "2",
    "llm_timeout_s": "240",
    "max_messages_per_task": "30",
    "emergency_stop": "0",
    "calls_enabled": "1",
    "automations_enabled": "1",
    "default_model": DEFAULT_MODEL,
    "rate_limit_per_min": "120",
    # Centralita real
    "max_ai_calls": "2",
    "call_max_minutes": "15",
    "recording_enabled": "0",
    "recording_disclosure": "1",
    "recording_retention_days": "30",
    "transcript_retention_days": "180",
    "human_hours": "1-5 09:00-18:00",
    "pbx_autostart": "1",
    "llm_force_offline": "0",
}
TEXT_SETTINGS = {"default_model", "human_hours"}

PBX_DIR = DATA_DIR / "pbx"
RECORDINGS_DIR = CALLS_DIR / "recordings"
AUDIOSOCKET_PORT = int(os.environ.get("ICO_AUDIOSOCKET_PORT", "9092"))
# Desde la VM de la centralita, el Mac (127.0.0.1) se alcanza en 192.168.5.2 (host.lima.internal)
PBX_HOST_FROM_VM = os.environ.get("ICO_PBX_HOST_FROM_VM", "192.168.5.2")
COLIMA_PROFILE = os.environ.get("ICO_COLIMA_PROFILE", "ico")
PBX_CONTAINER = "ico-asterisk"

for d in (DATA_DIR, KNOWLEDGE_DIR, DELIVERABLES_DIR, CALLS_DIR, LOG_DIR, BACKUP_DIR, PBX_DIR, RECORDINGS_DIR):
    d.mkdir(parents=True, exist_ok=True)
