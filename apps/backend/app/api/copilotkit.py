"""CopilotKit AG-UI endpoints for Luminara Desktop."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.copilotkit_service import get_copilotkit_service

logger = logging.getLogger("luminara.api.copilotkit")

router = APIRouter(prefix="/copilotkit", tags=["copilotkit"])


class CopilotMessage(BaseModel):
    role: str
    content: str = ""


class CopilotRunRequest(BaseModel):
    threadId: Optional[str] = None
    runId: Optional[str] = None
    messages: List[CopilotMessage] = Field(default_factory=list)
    actions: List[Dict[str, Any]] = Field(default_factory=list)
    properties: Dict[str, Any] = Field(default_factory=dict)
    demo: Optional[bool] = None


class ActionResponseRequest(BaseModel):
    actionId: str
    threadId: Optional[str] = None
    toolCallId: Optional[str] = None
    decision: str = Field(description="APPROVED | REJECTED | EDITED")
    editedPayload: Optional[Dict[str, Any]] = None
    note: Optional[str] = None


@router.post("")
async def copilotkit_run(body: CopilotRunRequest, request: Request):
    """
    Main AG-UI runtime endpoint (CopilotKit runtimeUrl target).
    Streams Server-Sent Events compatible with @copilotkit/react-core.
    """
    svc = get_copilotkit_service()
    demo_flag = body.demo
    if demo_flag is None:
        demo_flag = request.query_params.get("demo", "").lower() in ("1", "true")

    raw_messages = [m.model_dump() for m in body.messages]

    async def event_generator():
        async for chunk in svc.run_agent_turn(
            raw_messages,
            thread_id=body.threadId,
            demo=demo_flag,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/action-response")
async def copilotkit_action_response(body: ActionResponseRequest):
    """Resume agent after renderAndWaitForResponse UI interaction."""
    svc = get_copilotkit_service()
    resolved = await svc.resolve_action(
        body.actionId,
        {
            "decision": body.decision,
            "editedPayload": body.editedPayload,
            "note": body.note,
            "threadId": body.threadId,
            "toolCallId": body.toolCallId,
            "resolvedAt": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat(),
        },
    )
    if not resolved:
        raise HTTPException(status_code=404, detail="No pending action for this id")
    await svc.push_state(
        agent_status="busy",
        current_task="Resuming after approval",
        pending_approvals=max(0, svc.get_state().get("pendingApprovals", 1) - 1),
        event="agent_acting",
    )
    await svc.push_state(agent_status="ready", current_task=None, event="agent_done")
    return {"ok": True, "actionId": body.actionId}


@router.get("/stream")
async def copilotkit_stream():
    """SSE stream of live agent / swarm state for useCoAgent + dashboard badges."""
    svc = get_copilotkit_service()

    async def event_generator():
        async for event in svc.subscribe():
            yield event

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/state")
async def copilotkit_state():
    """Snapshot for initial hydrate."""
    return get_copilotkit_service().get_state()
