import os
import sys
import tempfile
import time
from pathlib import Path

import pytest

TMP = tempfile.mkdtemp(prefix="ico_test_")
os.environ["ICO_DATA_DIR"] = TMP
os.environ["ICO_STT_BACKEND"] = "faster"  # las pruebas nunca arrancan el reconocedor MLX
os.environ["ICO_BACKUP_DIR"] = str(Path(TMP) / "backups")
os.environ["OLLAMA_URL"] = "http://127.0.0.1:9"  # nunca hablar con un Ollama real en las pruebas
import socket as _s
_k = _s.socket(); _k.bind(("127.0.0.1", 0)); os.environ["ICO_AUDIOSOCKET_PORT"] = str(_k.getsockname()[1]); _k.close()
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import llm  # noqa: E402
from tests_fake_llm import fake_llm, fake_stt, fake_tts  # noqa: E402
from app import audiosocket  # noqa: E402

llm.set_test_provider(fake_llm)
audiosocket.stt_fn = fake_stt   # reconocimiento de voz de pruebas (en el Mac: faster-whisper)
audiosocket.tts_fn = fake_tts   # síntesis de pruebas (en el Mac: voces de macOS)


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


import asyncio as _asyncio
import pytest as _pytest


@_pytest.fixture(autouse=True)
def _fresh_event_loop():
    """asyncio.run() (usado en algunos tests) deja el hilo principal sin bucle y rompe los tests siguientes que lo piden."""
    _asyncio.set_event_loop(_asyncio.new_event_loop())
    yield
