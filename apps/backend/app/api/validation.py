"""Multi-party validation REST API."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.validation_service import ValidationService

router = APIRouter(prefix="/validation", tags=["validation"])


class ValidateRequest(BaseModel):
    agent_output: str = ""
    task_body: str = ""
    task_type: str = "content"
    board: Optional[str] = None
    profile_id: str = "default"
    mock: Optional[bool] = None


class ResolveArbitrationRequest(BaseModel):
    human_verdict: str
    arbitrator: str = "human"
    board: Optional[str] = None
    notes: str = ""


@router.post("/validate/{task_id}")
async def validate_task(
    task_id: str,
    body: ValidateRequest,
    db: Session = Depends(get_db),
):
    svc = ValidationService(db)
    result = await svc.run_validation(
        task_id,
        agent_output=body.agent_output,
        task_body=body.task_body,
        task_type=body.task_type,
        board=body.board,
        profile_id=body.profile_id,
        mock=body.mock,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=404, detail=result.get("error", "not found"))
    return result


@router.get("/consensus/{task_id}")
async def get_consensus(task_id: str):
    data = ValidationService().get_consensus(task_id)
    if not data:
        raise HTTPException(status_code=404, detail="No consensus for task")
    return data


@router.get("/arbitration")
async def list_arbitration():
    return {"cases": ValidationService().list_arbitration()}


@router.get("/arbitration/{case_id}")
async def get_arbitration(case_id: str):
    data = ValidationService().get_arbitration(case_id)
    if not data:
        raise HTTPException(status_code=404, detail="Case not found")
    return data


@router.post("/arbitration/{case_id}/resolve")
async def resolve_arbitration(case_id: str, body: ResolveArbitrationRequest):
    try:
        return ValidationService().resolve_arbitration(
            case_id,
            body.human_verdict,
            body.arbitrator,
            board=body.board,
            notes=body.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/history/{task_id}")
async def validation_history(task_id: str):
    return {"task_id": task_id, "history": ValidationService().get_history(task_id)}


@router.get("/stats")
async def validation_stats():
    return ValidationService().stats()
