"""Servidor para pruebas de interfaz (Playwright) con la IA de pruebas determinista."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("ICO_DATA_DIR", tempfile.mkdtemp(prefix="ico_ui_"))
os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app import llm  # noqa: E402
from tests_fake_llm import fake_llm  # noqa: E402

llm.set_test_provider(fake_llm)
import uvicorn  # noqa: E402
from app import main  # noqa: E402

print("TOKEN", main.owner_token(), flush=True)
uvicorn.run(main.app, host="127.0.0.1", port=int(os.environ.get("PORT", "8799")), log_level="warning")
