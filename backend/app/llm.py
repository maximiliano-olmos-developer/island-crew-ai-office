import os
"""Cliente de Ollama (IA local, coste cero). Sin claves de API externas."""
import asyncio
import json
import re
import time
from collections import deque
from typing import Any, Awaitable, Callable, Dict, List, Optional

import httpx

from . import config, db, events

Provider = Callable[[str, List[Dict[str, str]], bool, float], Awaitable[str]]
_provider: Optional[Provider] = None  # solo para pruebas automatizadas
_semaphore: Optional[asyncio.Semaphore] = None
_pulls: Dict[str, Dict[str, Any]] = {}
TRACE: "deque[Dict[str, Any]]" = deque(maxlen=300)  # una entrada por petición real a Ollama (medición, sin contenido de llamadas)


def _trace(kind: str, model: str, num_ctx: int, t0: float, t_first: Optional[float], ev: Dict[str, Any]) -> None:
    ns = lambda k: round((ev.get(k) or 0) / 1e6)  # noqa: E731
    TRACE.append({"kind": kind, "model": model, "num_ctx": num_ctx, "wall_ms": round((time.monotonic() - t0) * 1000),
                  "first_token_ms": round((t_first - t0) * 1000) if t_first else None,
                  "load_ms": ns("load_duration"), "prompt_tokens": ev.get("prompt_eval_count"), "cached_tokens": ev.get("prompt_eval_cached_count"), "prompt_ms": ns("prompt_eval_duration"),
                  "gen_tokens": ev.get("eval_count"), "gen_ms": ns("eval_duration"), "ollama_total_ms": ns("total_duration")})


LIVE_PROBE: Optional[Callable[[], bool]] = None  # lo registra phone: ¿hay una llamada de voz en curso?


def num_ctx() -> int:
    return max(2048, db.setting_int("llm_num_ctx") or 8192)


def keep_alive() -> str:
    return db.get_setting("llm_keep_alive") or "12h"


async def yield_to_calls(max_s: float = 120.0, grace: float = 5.0) -> None:
    """Los trabajos de fondo (resúmenes, CRM, oficina) esperan a que no haya una llamada de voz en curso y a que pasen `grace`
    segundos de calma (por si entra otra llamada enseguida), con tope de espera. Así no compiten por el modelo con quien
    está hablando. Con el proveedor de pruebas no espera."""
    if _provider is not None or LIVE_PROBE is None:
        return
    t0, quiet = time.monotonic(), None
    while time.monotonic() - t0 < max_s:
        try:
            live = LIVE_PROBE()
        except Exception:  # noqa: BLE001
            return
        now = time.monotonic()
        if live:
            quiet = None
        else:
            quiet = quiet or now
            if now - quiet >= grace:
                return
        await asyncio.sleep(0.25)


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


CLOUD_URL = "https://api.groq.com/openai/v1/chat/completions"
CLOUD_MODELS = [m.strip() for m in os.environ.get("ICO_CLOUD_MODELS", "openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b").split(",") if m.strip()]
CLOUD_MODEL = CLOUD_MODELS[0]  # (el límite gratuito es 8000 tokens/min POR MODELO: al agotarse uno se pasa al siguiente)
_cloud = {"fails": 0, "off_until": 0.0, "model_off": {}}


def _cloud_key() -> str:
    """Clave gratuita de Groq (variable GROQ_API_KEY o archivo .env del proyecto). Sin clave, todo sigue en local."""
    k = os.environ.get("GROQ_API_KEY", "").strip()
    if k:
        return k
    try:
        for line in (config.BASE_DIR / ".env").read_text().splitlines():
            if line.startswith("GROQ_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"\'')
    except Exception:  # noqa: BLE001
        pass
    return ""


async def _cloud_stream(messages: List[Dict[str, str]], on_text: Optional[Callable[[str], Awaitable[None]]], temperature: float, num_predict: int, model: str = CLOUD_MODEL) -> str:
    """Cerebro en la nube para llamadas: solo viaja el texto de la conversación (nunca el audio). Si falla, el llamador usa Ollama."""
    body = {"model": model, "messages": messages, "stream": True, "temperature": temperature, "max_tokens": max(80, num_predict),
            "response_format": {"type": "json_object"}}
    if "qwen" in model:
        body["reasoning_effort"] = "none"
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"  # sin razonamiento largo: la primera palabra llega en ~0,3 s
    text, t0, t_first = "", time.monotonic(), None
    async with httpx.AsyncClient(timeout=httpx.Timeout(8.0, connect=3.0)) as c:
        async with c.stream("POST", CLOUD_URL, json=body, headers={"Authorization": f"Bearer {_cloud_key()}"}) as r:
            if r.status_code >= 400:
                if r.status_code == 429:
                    _cloud["model_off"][model] = time.monotonic() + 45
                raise LLMUnavailable(f"Nube respondió {r.status_code}")
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    piece = ((json.loads(payload).get("choices") or [{}])[0].get("delta") or {}).get("content") or ""
                except ValueError:
                    continue
                if piece:
                    t_first = t_first or time.monotonic()
                    text += piece
                    if on_text:
                        await on_text(text)
    _trace("cloud", model, 0, t0, t_first, {})
    return text


async def chat_stream_json(messages: List[Dict[str, str]], on_text: Optional[Callable[[str], Awaitable[None]]] = None, *,
                           model: Optional[str] = None, temperature: float = 0.3, num_predict: int = 260,
                           timeout: float = 45.0) -> Dict[str, Any]:
    """Para llamadas: va entregando el texto según se genera (para hablar la primera frase cuanto antes),
    con prioridad sobre las tareas de la oficina (no espera turno) y contexto corto para responder rápido."""
    model = model or current_model()
    if db.setting_int("llm_force_offline"):
        raise LLMUnavailable("IA desconectada para la prueba de recuperación (Test G)")
    if _provider is None and num_predict > 1 and time.monotonic() >= _cloud["off_until"] and _cloud_key():
        for cm in CLOUD_MODELS:
            if time.monotonic() < _cloud["model_off"].get(cm, 0.0):
                continue
            try:
                ctext = await _cloud_stream(messages, on_text, temperature, num_predict, cm)
                cdata = parse_json(ctext)
                if cdata:
                    _cloud["fails"] = 0
                    return cdata
            except httpx.ConnectError:
                break  # sin internet: directo al modelo local
            except Exception:  # noqa: BLE001  (límite gratuito de ese modelo, error…): se prueba el siguiente
                continue
        _cloud["fails"] += 1
        if _cloud["fails"] >= 3:
            _cloud["off_until"] = time.monotonic() + 30  # medio minuto en local antes de volver a probar la nube
    if _provider is not None:
        text = await _provider(model, messages, True, temperature)
        if on_text:
            await on_text(text)
    else:
        body: Dict[str, Any] = {"model": model, "messages": messages, "stream": True, "format": "json", "keep_alive": keep_alive(),
                                "options": {"temperature": temperature, "num_ctx": num_ctx(), "num_predict": num_predict}}
        text = ""
        t0, t_first, last = time.monotonic(), None, {}
        try:
            async with httpx.AsyncClient(timeout=timeout) as c:
                async with c.stream("POST", f"{config.OLLAMA_URL}/api/chat", json=body) as r:
                    if r.status_code == 404:
                        raise LLMUnavailable(f"El modelo «{model}» no está descargado. Descárgalo en Modelos IA.")
                    if r.status_code >= 400:
                        raise LLMUnavailable(f"Ollama respondió {r.status_code}")
                    async for line in r.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            ev = json.loads(line)
                        except ValueError:
                            continue
                        piece = (ev.get("message") or {}).get("content", "")
                        if piece and t_first is None:
                            t_first = time.monotonic()
                        text += piece
                        if on_text:
                            await on_text(text)
                        if ev.get("done"):
                            last = ev
                            break
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise LLMUnavailable("Ollama no está en marcha.") from e
        finally:
            _trace("stream", model, num_ctx(), t0, t_first, last)
    data = parse_json(text)
    if data or num_predict <= 1:  # el precalentamiento no necesita respuesta
        return data
    return await chat_json(messages, model=model, temperature=temperature)


def partial_reply(text: str) -> str:
    """Lee el valor de "reply" de un JSON a medio generar (para poder decir ya la primera frase)."""
    m = re.search(r'"reply"\s*:\s*"', text)
    if not m:
        return ""
    out, i, esc = [], m.end(), False
    while i < len(text):
        ch = text[i]
        if esc:
            out.append({"n": " ", "t": " ", '"': '"', "\\": "\\"}.get(ch, ch))
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == '"':
            return "".join(out) + "\x00"  # \x00 = la respuesta ya está completa
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def first_sentence(partial: str) -> str:
    """Primera frase completa de la respuesta parcial ('' si aún no la hay)."""
    done = partial.endswith("\x00")
    p = partial.rstrip("\x00")
    m = re.search(r"^(.{12,}?[.!?…])(\s|$)", p, re.S)
    if m and (m.group(2) or done):
        return m.group(1).strip()
    return p.strip() if done else ""


async def chat(messages: List[Dict[str, str]], *, model: Optional[str] = None, json_mode: bool = False,
               temperature: float = 0.4, timeout: Optional[float] = None, yield_to_calls_: bool = False) -> str:
    model = model or current_model()
    timeout = timeout or float(db.setting_int("llm_timeout_s"))
    if db.setting_int("llm_force_offline"):
        raise LLMUnavailable("IA desconectada para la prueba de recuperación (Test G)")
    if yield_to_calls_:
        await yield_to_calls()
    async with _sem():
        if _provider is not None:
            return await _provider(model, messages, json_mode, temperature)
        body: Dict[str, Any] = {"model": model, "messages": messages, "stream": False,
                                "options": {"temperature": temperature, "num_ctx": num_ctx()}, "keep_alive": keep_alive()}
        if json_mode:
            body["format"] = "json"
        t0 = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=timeout) as c:
                r = await c.post(f"{config.OLLAMA_URL}/api/chat", json=body)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise LLMUnavailable("Ollama no está en marcha. Ábrelo o pulsa «Arrancar IA» en Modelos IA.") from e
        try:
            _trace("chat", model, body["options"]["num_ctx"], t0, None, r.json())
        except Exception:  # noqa: BLE001
            pass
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
        await c.post(f"{config.OLLAMA_URL}/api/generate", json={"model": name, "prompt": "", "keep_alive": keep_alive()})
    events.emit("model.loaded", details={"model": name})


async def unload(name: str) -> None:
    async with httpx.AsyncClient(timeout=30) as c:
        await c.post(f"{config.OLLAMA_URL}/api/generate", json={"model": name, "prompt": "", "keep_alive": 0})
    events.emit("model.unloaded", details={"model": name})
