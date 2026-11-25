"""Fase 3.1 — latencia: contexto único, ciclo de vida del modelo, prompt estable para la caché, trabajos de fondo."""
import asyncio
import time

import pytest

from app import agents, db, llm, phone


@pytest.fixture(autouse=True)
def _end_calls():
    yield
    for c in db.query("SELECT id FROM calls WHERE status='ACTIVE'"):
        try:
            phone.end(c["id"], "test")
        except Exception:  # noqa: BLE001
            pass


def _reception_call():
    ext = next(e for e in phone.extensions() if e["department"] == "RECEPTION")
    c = phone.start(ext["extension"], "Prueba", "TEXT")
    db.execute("UPDATE calls SET mode='SIP' WHERE id=?", (c["id"],))
    return phone._call(c["id"]), agents.get(ext["agent_id"])


def test_one_context_size_and_keepalive(client):
    assert llm.num_ctx() == 8192 and llm.keep_alive() == "12h"
    db.set_setting("llm_num_ctx", "6144"); db.set_setting("llm_keep_alive", "2h")
    try:
        assert llm.num_ctx() == 6144 and llm.keep_alive() == "2h"
    finally:
        db.set_setting("llm_num_ctx", "8192"); db.set_setting("llm_keep_alive", "12h")


def test_background_waits_for_live_call_but_not_forever(client):
    prev_p, prev_probe = llm._provider, llm.LIVE_PROBE
    llm.set_test_provider(None)
    try:
        llm.LIVE_PROBE = lambda: False
        t = time.monotonic(); asyncio.run(llm.yield_to_calls(5, grace=0)); assert time.monotonic() - t < 0.3  # sin llamada ni calma pedida: no espera
        state = {"n": 0}

        def busy():
            state["n"] += 1
            return state["n"] < 3  # ocupado dos consultas y luego libre
        llm.LIVE_PROBE = busy
        t = time.monotonic(); asyncio.run(llm.yield_to_calls(5, grace=0)); assert 0.3 < time.monotonic() - t < 3
        llm.LIVE_PROBE = lambda: True
        t = time.monotonic(); asyncio.run(llm.yield_to_calls(1.2, grace=0)); assert 1.0 < time.monotonic() - t < 2.5  # con tope: nunca bloquea
        llm.LIVE_PROBE = lambda: False
        t = time.monotonic(); asyncio.run(llm.yield_to_calls(5, grace=0.8)); assert 0.7 < time.monotonic() - t < 2  # calma antes de empezar
    finally:
        llm._provider, llm.LIVE_PROBE = prev_p, prev_probe


def test_with_test_provider_background_never_waits(client):
    llm.LIVE_PROBE = lambda: True
    try:
        t = time.monotonic(); asyncio.run(llm.yield_to_calls(5)); assert time.monotonic() - t < 0.2
    finally:
        llm.LIVE_PROBE = phone._voice_call_active


def test_prompt_has_transfer_context_not_object_dump(client):
    c, a = _reception_call()
    db.execute("UPDATE calls SET context=? WHERE id=?", ("Cliente conocido: Carla, hotel Sol.", c["id"]))
    c = phone._call(c["id"])
    _, user = phone._turn_prompt(c, a, "Hola")
    assert "CallContext(" not in user and "Cliente conocido: Carla" in user


def test_prewarm_prefix_equals_real_turn_prefix(client):
    """La parte fija del prompt (lo que Ollama guarda en caché) es idéntica en el precalentamiento y en el turno real."""
    c, a = _reception_call()
    real_static, _ = phone._turn_prompt(c, a, "Hola, tengo un hotel")
    dummy = {"context": "", "transfers": [], "task_id": None, "extension": "", "transcript": [], "mode": "SIP", "metrics": {}}
    warm_static, _ = phone._turn_prompt(dummy, a, "")
    assert warm_static == real_static


def test_fixed_prefix_stable_between_turns(client):
    c, a = _reception_call()
    s1, u1 = phone._turn_prompt(c, a, "Tengo un hotel en Corralejo")
    phone._add(c["id"], "caller", "Tengo un hotel en Corralejo", c["extension"])
    s2, u2 = phone._turn_prompt(phone._call(c["id"]), a, "Cuatro camareros")
    assert s1 == s2  # la parte fija (la que Ollama guarda en caché) no cambia entre turnos
    assert u2.rstrip().endswith("Responde SOLO con el JSON.") and u2.index("Conversación:") > u2.index("Acciones ya realizadas")


def test_trace_records_each_model_request(client):
    n = len(llm.TRACE)
    llm._trace("stream", "m", 8192, time.monotonic(), None, {"load_duration": 2_000_000_000, "prompt_eval_count": 10, "prompt_eval_cached_count": 4})
    t = list(llm.TRACE)[n:]
    assert len(t) == 1 and t[0]["load_ms"] == 2000 and t[0]["cached_tokens"] == 4
