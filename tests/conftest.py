import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

TMP = tempfile.mkdtemp(prefix="ico_test_")
os.environ["ICO_DATA_DIR"] = TMP
os.environ["ICO_BACKUP_DIR"] = str(Path(TMP) / "backups")
os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"  # nunca hablar con un Ollama real en las pruebas
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import llm  # noqa: E402
from tests_fake_llm import fake_llm  # noqa: E402

llm.set_test_provider(fake_llm)


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient
    from app import main
    with TestClient(main.app) as c:
        c.headers.update({"x-owner-token": main.owner_token()})
        yield c


def wait_for(fn, timeout=20.0, every=0.2):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = fn()
        if last:
            return last
        time.sleep(every)
    raise AssertionError(f"Condición no cumplida a tiempo; último valor: {last}")
