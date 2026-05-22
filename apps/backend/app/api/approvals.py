"""Approval queue routes."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import ApprovalEditRequest, ApprovalRejectRequest
from app.services.approval_service import ApprovalService
from services.approval_models import ApprovalRecord
from services.audit_log import export_log, get_log
from services.budget_guard import BudgetGuard

router = APIRouter(prefix="/approvals", tags=["approvals"])


def _serialize_record(rec: ApprovalRecord) -> dict:
    preview = rec.payload or {}
    body_preview = str(
        preview.get("body")
        or preview.get("draft")
        or preview.get("markdown")
        or preview.get("description")
        or ""
    )[:200]
    return {
        "id": rec.id,
        "type": rec.type,
        "title": rec.title,
        "description": rec.description,
        "status": rec.status,
        "profile_id": rec.profile_id,
        "risk_level": rec.risk_level,
        "payload_preview": preview,
        "body_preview": body_preview,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "resolved_at": rec.resolved_at.isoformat() if rec.resolved_at else None,
        "resolved_by": rec.resolved_by,
        "note": rec.note,
    }


def _serialize(approval) -> dict:
    if isinstance(approval, ApprovalRecord):
        return _serialize_record(approval)
    payload = approval.payload
    try:
        preview = json.loads(payload) if isinstance(payload, str) else (payload or {})
    except json.JSONDecodeError:
        preview = {"raw": payload}
    body_preview = ""
    if isinstance(preview, dict):
        body_preview = str(
            preview.get("body")
            or preview.get("draft")
            or preview.get("markdown")
            or preview.get("description")
            or ""
        )[:200]
    return {
        "id": approval.id,
        "type": approval.type,
        "title": approval.title,
        "description": approval.description,
        "status": approval.status,
        "profile_id": approval.profile_id,
        "risk_level": getattr(approval, "risk_level", "MEDIUM"),
        "payload_preview": preview,
        "body_preview": body_preview,
        "created_at": approval.created_at.isoformat() if approval.created_at else None,
        "resolved_at": approval.resolved_at.isoformat() if approval.resolved_at else None,
        "resolved_by": approval.resolved_by,
        "note": approval.note,
    }


@router.get("")
async def list_approvals(
    profile_id: Optional[str] = None,
    status: Optional[str] = "pending",
    db: Session = Depends(get_db),
):
    svc = ApprovalService(db)
    core = svc.get_core()
    if status == "pending":
        rows = core.get_pending(profile_id)
        return {"approvals": [_serialize_record(r) for r in rows]}
    history = core.store.list_history(profile_id=profile_id)
    return {"approvals": [_serialize_record(r) for r in history]}


@router.get("/budget-summary")
async def budget_summary():
    return BudgetGuard().get_spend_summary()


@router.get("/audit")
async def audit_log(profile_id: Optional[str] = None, limit: int = 100):
    entries = get_log(profile_id, limit=limit)
    return {
        "entries": [e.__dict__ for e in entries],
        "csv": export_log(profile_id),
    }


@router.post("/approve-all-safe")
async def approve_all_safe(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = ApprovalService(db)
    result = svc.get_core().approve_all_safe(profile_id, actor="user")
    executed = []
    for aid in result["approval_ids"]:
        row = svc._orm_row(aid)
        if row:
            executed.append(svc.execute_approved_action(row, actor="user"))
    return {**result, "executions": executed}


@router.post("/{approval_id}/approve")
async def approve(approval_id: str, db: Session = Depends(get_db)):
    svc = ApprovalService(db)
    row = svc.get_core().approve(approval_id, actor="user")
    if not row:
        raise HTTPException(status_code=404, detail="Approval not found")
    orm = svc._orm_row(approval_id)
    result = svc.execute_approved_action(orm, actor="user")
    return {"success": True, "approval": _serialize(orm), "execution": result}


@router.post("/{approval_id}/reject")
async def reject(
    approval_id: str,
    body: ApprovalRejectRequest,
    db: Session = Depends(get_db),
):
    svc = ApprovalService(db)
    row = svc.get_core().reject(approval_id, body.reason or "Rejected", actor="user")
    if not row:
        raise HTTPException(status_code=404, detail="Approval not found")
    return {"success": True, "approval": _serialize(svc._orm_row(approval_id))}


@router.post("/{approval_id}/edit")
async def edit_and_approve(
    approval_id: str,
    body: ApprovalEditRequest,
    db: Session = Depends(get_db),
):
    svc = ApprovalService(db)
    row = svc.get_core().approve(
        approval_id,
        editor_note=body.note,
        edited_payload=body.payload,
        actor="user",
    )
    if not row:
        raise HTTPException(status_code=404, detail="Approval not found")
    orm = svc._orm_row(approval_id)
    result = svc.execute_approved_action(orm, actor="user")
    return {"success": True, "approval": _serialize(orm), "execution": result}


@router.get("/history")
async def history(
    profile_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    svc = ApprovalService(db)
    rows = svc.get_core().store.list_history(profile_id=profile_id)
    return {"history": [_serialize_record(r) for r in rows]}


@router.post("/expire")
async def expire_stale(db: Session = Depends(get_db), days: int = 7):
    count = ApprovalService(db).get_core().expire_old(days)
    return {"expired": count}
