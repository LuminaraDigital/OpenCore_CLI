"""Marketing intelligence routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.intelligence_service import IntelligenceService

router = APIRouter(prefix="/intelligence", tags=["intelligence"])


@router.post("/run-weekly")
async def run_weekly(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    try:
        return svc.run_weekly(profile_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/latest-report")
async def latest_report(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    report = svc.latest_report(profile_id)
    if not report:
        raise HTTPException(status_code=404, detail="No report found")
    return report


@router.get("/action-queue")
async def action_queue(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    return {"items": svc.action_queue(profile_id)}


@router.post("/action/{action_id}/dismiss")
async def dismiss_action(action_id: str, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    if not svc.dismiss_action(action_id):
        raise HTTPException(status_code=404, detail="Action not found")
    return {"success": True, "action_id": action_id}


@router.get("/anomalies")
async def anomalies(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    return {"anomalies": svc.anomalies(profile_id)}


@router.get("/goal-context")
async def get_goal_context(profile_id: str = "default"):
    from services.luminara_goal_context import build_goal_stack

    return build_goal_stack(profile_id)


@router.post("/morning-briefing")
async def morning_briefing(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    svc = IntelligenceService(db)
    return svc.morning_briefing(profile_id)
