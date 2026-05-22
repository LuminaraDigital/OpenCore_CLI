"""Forward kanban SSE events into CopilotKit AG-UI stream."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)

_EVENT_MAP = {
    "task_created": "kanban_task_created",
    "task_claimed": "kanban_task_claimed",
    "task_completed": "kanban_task_completed",
    "task_blocked": "kanban_task_blocked",
    "completion_judge_result": "kanban_judge_verdict",
    "heartbeat_missed": "kanban_heartbeat_missed",
    "task_promoted": "kanban_dispatcher_tick",
}


def forward_kanban_event(event_type: str, payload: Dict[str, Any]) -> None:
    mapped = _EVENT_MAP.get(event_type)
    if not mapped:
        return
    try:
        from app.services.copilotkit_service import get_copilotkit_service

        svc = get_copilotkit_service()
        loop = None
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            pass
        if loop and loop.is_running():
            loop.create_task(svc._broadcast(mapped, payload))
        else:
            asyncio.run(svc._broadcast(mapped, payload))
    except Exception as exc:
        logger.debug("CopilotKit kanban forward skipped: %s", exc)
