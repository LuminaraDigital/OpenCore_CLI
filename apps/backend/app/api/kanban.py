"""Kanban REST API — marketing operations board."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services import kanban_service as svc
from services.kanban import kanban_events
from services.kanban.dispatcher_manager import get_dispatcher
from services.kanban import obsidian_bridge
from services.kanban import rituals

router = APIRouter(prefix="/kanban", tags=["kanban"])


class CreateBoardRequest(BaseModel):
    slug: str
    name: Optional[str] = None


class CreateTaskRequest(BaseModel):
    title: str
    body: Optional[str] = None
    assignee: Optional[str] = None
    priority: int = 0
    tenant: Optional[str] = None
    workspace_kind: Optional[str] = None
    workspace_path: Optional[str] = None
    parent_ids: List[str] = Field(default_factory=list)
    task_type: Optional[str] = None
    triage: bool = False
    board: Optional[str] = None


class PatchTaskRequest(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    priority: Optional[int] = None
    board: Optional[str] = None


class AssignRequest(BaseModel):
    assignee: str
    board: Optional[str] = None


class BlockRequest(BaseModel):
    reason: str
    board: Optional[str] = None


class CompleteRequest(BaseModel):
    agent_output: str = ""
    profile_id: str = "default"
    board: Optional[str] = None


class LinkRequest(BaseModel):
    child_id: str
    board: Optional[str] = None


class CommentRequest(BaseModel):
    author: str
    body: str
    board: Optional[str] = None


class RitualBoardRequest(BaseModel):
    board: Optional[str] = None
    days: int = 7


class TemplateRunRequest(BaseModel):
    template: str
    profile_id: str
    board: Optional[str] = None
    week: Optional[str] = None
    month: Optional[str] = None
    batch_size: Optional[int] = None
    client_name: Optional[str] = None


class TriageGoalRequest(BaseModel):
    goal: str
    board: Optional[str] = None
    profile_id: Optional[str] = None
    connector_data: Optional[dict] = None


class OrchestrateRequest(BaseModel):
    goal: str
    profile_id: Optional[str] = None
    board: Optional[str] = None
    connector_data: Optional[dict] = None


@router.get("/boards")
async def list_boards():
    return {"boards": svc.list_boards()}


@router.post("/boards")
async def create_board(body: CreateBoardRequest):
    meta = svc.create_board(body.slug, body.name)
    return meta


@router.get("/boards/{slug}/stats")
async def board_stats(slug: str):
    return svc.board_stats(slug)


@router.get("/tasks")
async def list_tasks(
    status: Optional[str] = None,
    assignee: Optional[str] = None,
    tenant: Optional[str] = None,
    board: Optional[str] = None,
):
    return {"tasks": svc.list_tasks(board=board, status=status, assignee=assignee, tenant=tenant)}


@router.post("/tasks")
async def create_task(body: CreateTaskRequest):
    task_id = svc.create_task(body.model_dump(), board=body.board)
    return {"task_id": task_id}


@router.get("/tasks/{task_id}")
async def get_task(task_id: str, board: Optional[str] = None):
    task = svc.get_task(task_id, board)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@router.patch("/tasks/{task_id}")
async def patch_task(task_id: str, body: PatchTaskRequest):
    ok = svc.patch_task(task_id, body.model_dump(exclude_unset=True), board=body.board)
    if not ok:
        raise HTTPException(404, "Task not found or no changes")
    return {"ok": True}


@router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, board: Optional[str] = None):
    return svc.archive_task(task_id, board)


@router.post("/tasks/{task_id}/assign")
async def assign_task(task_id: str, body: AssignRequest):
    return svc.assign_task(task_id, body.assignee, body.board)


@router.post("/tasks/{task_id}/block")
async def block_task(task_id: str, body: BlockRequest):
    return svc.block_task(task_id, body.reason, body.board)


@router.post("/tasks/{task_id}/unblock")
async def unblock_task(task_id: str, board: Optional[str] = None):
    return svc.unblock_task(task_id, board)


@router.post("/tasks/{task_id}/complete")
async def complete_task(
    task_id: str,
    body: CompleteRequest,
    db: Session = Depends(get_db),
):
    return svc.complete_task_for_approval(
        task_id,
        agent_output=body.agent_output,
        profile_id=body.profile_id,
        board=body.board,
        db_session=db,
    )


@router.post("/tasks/{task_id}/reclaim")
async def reclaim_task(task_id: str, board: Optional[str] = None):
    return svc.reclaim_task(task_id, board)


@router.post("/tasks/{task_id}/link")
async def link_task(task_id: str, body: LinkRequest):
    svc.link_tasks(task_id, body.child_id, body.board)
    return {"ok": True}


@router.delete("/tasks/{task_id}/link/{child_id}")
async def unlink_task(task_id: str, child_id: str, board: Optional[str] = None):
    ok = svc.unlink_tasks(task_id, child_id, board)
    return {"ok": ok}


@router.get("/tasks/{task_id}/comments")
async def task_comments(task_id: str, board: Optional[str] = None):
    return {"comments": svc.get_comments(task_id, board)}


@router.post("/tasks/{task_id}/comments")
async def add_comment(task_id: str, body: CommentRequest):
    svc.add_comment(task_id, body.author, body.body, body.board)
    return {"ok": True}


@router.get("/tasks/{task_id}/events")
async def task_events(task_id: str, board: Optional[str] = None):
    return {"events": svc.get_events(task_id, board)}


@router.get("/tasks/{task_id}/logs")
async def task_logs(task_id: str, board: Optional[str] = None):
    return {"log": svc.tail_logs(task_id, board)}


@router.get("/dispatcher/status")
async def dispatcher_status():
    return get_dispatcher().get_status().__dict__


@router.post("/dispatcher/start")
async def dispatcher_start():
    return get_dispatcher().start().__dict__


@router.post("/dispatcher/stop")
async def dispatcher_stop():
    return get_dispatcher().stop().__dict__


@router.post("/dispatcher/tick")
async def dispatcher_tick():
    return get_dispatcher().manual_tick()


@router.get("/stream")
async def kanban_stream():
    async def gen():
        async for event in kanban_events.subscribe():
            yield kanban_events.format_sse(event)

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/rituals/standup")
async def ritual_standup(body: RitualBoardRequest):
    return rituals.standup_report(body.board)


@router.post("/rituals/velocity")
async def ritual_velocity(body: RitualBoardRequest):
    return rituals.velocity_report(body.board, body.days)


@router.post("/rituals/decompose/{task_id}")
async def ritual_decompose(task_id: str, board: Optional[str] = None):
    return rituals.decompose_task(task_id, board)


@router.post("/orchestrate")
async def orchestrate_goal(body: OrchestrateRequest):
    """NL goal → weekly intelligence (or future flows): kanban + swarm + approvals."""
    return svc.orchestrate_from_goal(
        body.goal,
        profile_id=body.profile_id,
        board=body.board,
        connector_data=body.connector_data,
    )


@router.post("/rituals/triage")
async def ritual_triage(body: TriageGoalRequest):
    if _WEEKLY_INTEL_GOAL(body.goal):
        return svc.orchestrate_from_goal(
            body.goal,
            profile_id=body.profile_id,
            board=body.board,
            connector_data=body.connector_data,
        )
    return rituals.triage_inbox(body.board)


def _WEEKLY_INTEL_GOAL(goal: str) -> bool:
    from services.kanban.goal_orchestrator import parse_goal

    return parse_goal(goal).kind == "weekly_intelligence"


@router.get("/templates")
async def list_templates():
    return {"templates": svc.list_template_names()}


@router.post("/templates/run")
async def run_template(body: TemplateRunRequest):
    kwargs: dict = {}
    if body.week:
        kwargs["week"] = body.week
    if body.month:
        kwargs["month"] = body.month
    if body.batch_size is not None:
        kwargs["batch_size"] = body.batch_size
    if body.client_name:
        kwargs["client_name"] = body.client_name
    return svc.instantiate_marketing_template(
        body.template, body.profile_id, board=body.board, **kwargs
    )


@router.get("/obsidian/status")
async def obsidian_status():
    return obsidian_bridge.bridge_status()


@router.post("/obsidian/sync")
async def obsidian_sync(board: Optional[str] = None):
    from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

    return obsidian_bridge.sync_to_obsidian(board or DEFAULT_BOARD_SLUG)


@router.post("/obsidian/pull")
async def obsidian_pull(board: Optional[str] = None):
    from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

    return obsidian_bridge.pull_from_obsidian(board or DEFAULT_BOARD_SLUG)
