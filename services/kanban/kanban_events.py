"""In-process SSE event bus for kanban UI updates."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections import deque
from typing import Any, AsyncIterator, Deque, Dict, List, Optional

_lock = threading.Lock()
_history: Deque[Dict[str, Any]] = deque(maxlen=500)
_subscribers: List[asyncio.Queue] = []


def emit(event_type: str, payload: Dict[str, Any]) -> None:
    event = {
        "type": event_type,
        "payload": payload,
        "ts": time.time(),
    }
    with _lock:
        _history.append(event)
        queues = list(_subscribers)
    for q in queues:
        try:
            q.put_nowait(event)
        except Exception:
            pass
    try:
        from services.kanban.copilotkit_bridge import forward_kanban_event

        forward_kanban_event(event_type, payload)
    except Exception:
        pass
    try:
        from services.employee_budget import on_kanban_event

        on_kanban_event(event_type, payload)
    except Exception:
        pass


def recent(limit: int = 50) -> List[Dict[str, Any]]:
    with _lock:
        return list(_history)[-limit:]


async def subscribe() -> AsyncIterator[Dict[str, Any]]:
    q: asyncio.Queue = asyncio.Queue()
    with _lock:
        _subscribers.append(q)
        backlog = list(_history)[-20:]
    for ev in backlog:
        await q.put(ev)
    try:
        while True:
            ev = await q.get()
            yield ev
    finally:
        with _lock:
            if q in _subscribers:
                _subscribers.remove(q)


def format_sse(event: Dict[str, Any]) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
