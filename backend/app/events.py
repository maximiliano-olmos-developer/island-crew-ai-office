"""Bus de eventos en tiempo real + registro de auditoría persistente."""
import asyncio
import json
import time
from typing import Any, Dict, Optional, Set

from . import db

_clients: Set[asyncio.Queue] = set()
_loop: Optional[asyncio.AbstractEventLoop] = None
listeners = []  # funciones (payload) -> None, p. ej. automatizaciones por evento

# Eventos que no se guardan en el registro (solo tiempo real) para no inflar la BD
_EPHEMERAL = {"agent.status", "system.metrics", "task.progress"}


def bind_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def subscribe() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=500)
    _clients.add(q)
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    _clients.discard(q)


def client_count() -> int:
    return len(_clients)


def emit(type_: str, *, actor: str = "system", department: Optional[str] = None, agent: Optional[str] = None,
         task_id: Optional[str] = None, details: Any = None, outcome: Optional[str] = None,
         data: Optional[Dict[str, Any]] = None) -> None:
    ts = time.time()
    det = details if isinstance(details, str) or details is None else json.dumps(details, ensure_ascii=False)
    if type_ not in _EPHEMERAL:
        db.execute(
            "INSERT INTO events(ts,type,actor,department,agent,task_id,details,outcome) VALUES(?,?,?,?,?,?,?,?)",
            (ts, type_, actor, department, agent, task_id, det, outcome),
        )
    payload = {"type": type_, "ts": ts, "actor": actor, "department": department, "agent": agent,
               "task_id": task_id, "details": det, "outcome": outcome, "data": data or {}}
    _broadcast(payload)
    for fn in list(listeners):
        try:
            fn(payload)
        except Exception:  # noqa: BLE001
            pass


def _broadcast(payload: Dict[str, Any]) -> None:
    def push():
        for q in list(_clients):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass
    if _loop is None:
        return
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is _loop:
        push()
    else:
        _loop.call_soon_threadsafe(push)
