"""Cliente de Ollama (IA local, coste cero). Sin claves de API externas."""
import asyncio
import json
import re
from typing import Any, Awaitable, Callable, Dict, List, Optional

import httpx

from . import config, db, events

Provider = Callable[[str, List[Dict[str, str]], bool, float], Awaitable[str]]
_provider: Optional[Provider] = None  # solo para pruebas automatizadas
_semaphore: Optional[asyncio.Semaphore] = None
_pulls: Dict[str, Dict[str, Any]] = {}


class LLMUnavailable(Exception):
    pass


def set_test_provider(p: Optional[Provider]) -> None:
    """Las pruebas inyectan un proveedor determinista. En producción siempre es Ollama."""
    global _provider
    _provider = p


def _sem() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(max(1, db.setting_int("max_workers")))
    return _semaphore


def current_model() -> str:
    return db.get_setting("default_model") or config.DEFAULT_MODEL


async def chat(messages: List[Dict[str, str]], *, model: Optional[str] = None, json_mode: bool = False,
               temperature: float = 0.4, timeout: Optional[float] = None) -> str:
    model = model or current_model()
    timeout = timeout or float(db.setting_int("llm_timeout_s"))
    if db.setting_int("llm_force_offline"):
        raise LLMUnavailable("IA desconectada para la prueba de recuperación (Test G)")
    async with _sem():
        if _provider is not None:
            return await _provider(model, messages, json_mode, temperature)
        body: Dict[str, Any] = {"model": model, "messages": messages, "stream": False,
                                "options": {"temperature": temperature, "num_ctx": 8192}, "keep_alive": "20m"}
        if json_mode:
            body["format"] = "json"
        try:
            async with httpx.AsyncClient(timeout=timeout) as c:
                r = await c.post(f"{config.OLLAMA_URL}/api/chat", json=body)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise LLMUnavailable("Ollama no está en marcha. Ábrelo o pulsa «Arrancar IA» en Modelos IA.") from e
        if r.status_code == 404:
            raise LLMUnavailable(f"El modelo «{model}» no está descargado. Descárgalo en Modelos IA.")
        if r.status_code >= 400:
            raise LLMUnavailable(f"Ollama respondió {r.status_code}: {r.text[:200]}")
        return r.json().get("message", {}).get("content", "")


def parse_json(text: str) -> Dict[str, Any]:
    """Extrae el primer objeto JSON de la respuesta del modelo."""
    try:
        v = json.loads(text)
        if isinstance(v, dict):
            return v
    except ValueError:
        pass
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            v = json.loads(m.group(0))
            if isinstance(v, dict):
                return v
        except ValueError:
            pass
    return {}


async def chat_json(messages: List[Dict[str, str]], **kw: Any) -> Dict[str, Any]:
    text = await chat(messages, json_mode=True, **kw)
    data = parse_json(text)
    if not data:
        # un reintento pidiendo explícitamente JSON
        messages = messages + [{"role": "assistant", "content": text[:2000]},
                               {"role": "user", "content": "Responde SOLO con un objeto JSON válido, sin texto adicional."}]
        data = parse_json(await chat(messages, json_mode=True, **kw))
    return data


# ---------------- Gestión de modelos ----------------
async def status() -> Dict[str, Any]:
    if _provider is not None:
        return {"online": True, "version": "test", "models": [{"name": current_model(), "size": 0}], "running": []}
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            v = (await c.get(f"{config.OLLAMA_URL}/api/version")).json()
            tags = (await c.get(f"{config.OLLAMA_URL}/api/tags")).json().get("models", [])
            ps = (await c.get(f"{config.OLLAMA_URL}/api/ps")).json().get("models", [])
        return {"online": True, "version": v.get("version"),
                "models": [{"name": m["name"], "size": m.get("size", 0), "modified": m.get("modified_at"),
                            "family": m.get("details", {}).get("family"),
                            "params": m.get("details", {}).get("parameter_size")} for m in tags],
                "running": [{"name": m["name"], "size_vram": m.get("size_vram", 0), "size": m.get("size", 0),
                             "expires": m.get("expires_at")} for m in ps]}
    except Exception:
        return {"online": False, "version": None, "models": [], "running": []}


def pulls() -> Dict[str, Dict[str, Any]]:
    return _pulls


async def pull(name: str) -> None:
    _pulls[name] = {"status": "iniciando", "completed": 0, "total": 0, "done": False, "error": None}
    events.emit("model.pull_started", details={"model": name})
    try:
        async with httpx.AsyncClient(timeout=None) as c:
            async with c.stream("POST", f"{config.OLLAMA_URL}/api/pull", json={"name": name, "stream": True}) as r:
                async for line in r.aiter_lines():
                    if not line:
                        continue
                    d = json.loads(line)
                    if "error" in d:
                        raise RuntimeError(d["error"])
                    p = _pulls[name]
                    p["status"] = d.get("status", p["status"])
                    if d.get("total"):
                        p["total"] = d["total"]
                        p["completed"] = d.get("completed", 0)
                    events.emit("model.pull_progress", data={"model": name, **p})
        _pulls[name].update(done=True, status="completado")
        events.emit("model.loaded", details={"model": name}, outcome="ok")
    except Exception as e:  # noqa: BLE001
        _pulls[name].update(done=True, error=str(e), status="error")
        events.emit("model.pull_failed", details={"model": name, "error": str(e)}, outcome="error")


async def delete(name: str) -> None:
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.request("DELETE", f"{config.OLLAMA_URL}/api/delete", json={"name": name})
        r.raise_for_status()
    events.emit("model.deleted", details={"model": name})


async def load(name: str) -> None:
    async with httpx.AsyncClient(timeout=300) as c:
        await c.post(f"{config.OLLAMA_URL}/api/generate", json={"model": name, "prompt": "", "keep_alive": "20m"})
    events.emit("model.loaded", details={"model": name})


async def unload(name: str) -> None:
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{config.OLLAMA_URL}/api/generate", json={"model": name, "prompt": "", "keep_alive": 0})
    events.emit("model.unloaded", details={"model": name})
