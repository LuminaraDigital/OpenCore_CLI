"""QA audit API — outcomes, performance, drift, SOUL updates."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.qa_service import QAService

router = APIRouter(prefix="/qa", tags=["qa"])


class OutcomeRequest(BaseModel):
    outcome_type: str = Field(..., description="email | seo | ads | report")
    data: Dict[str, Any] = Field(default_factory=dict)
    employee_name: Optional[str] = None
    profile_id: Optional[str] = None


class SoulUpdateRequest(BaseModel):
    task_id: str
    finding: str
    anti_pattern: bool = False


@router.post("/audit/run")
async def run_weekly_audit(db: Session = Depends(get_db)):
    return QAService(db).run_weekly_audit()


@router.get("/audit/latest")
async def latest_audit(db: Session = Depends(get_db)):
    data = QAService(db).get_latest_audit()
    if not data:
        raise HTTPException(status_code=404, detail="No QA audit runs yet")
    return data


@router.get("/audit/history")
async def audit_history(limit: int = 20, db: Session = Depends(get_db)):
    return {"history": QAService(db).list_audit_history(limit=limit)}


@router.get("/audit/runs/{run_id}")
async def get_audit_run(run_id: str, db: Session = Depends(get_db)):
    data = QAService(db).get_audit_run(run_id)
    if not data:
        raise HTTPException(status_code=404, detail="Audit run not found")
    return data


@router.get("/findings/recent")
async def recent_findings(limit: int = 25, db: Session = Depends(get_db)):
    return {"findings": QAService(db).list_recent_findings(limit=limit)}


@router.get("/performance/{employee_name}")
async def employee_performance(employee_name: str, days: int = 30):
    return QAService().get_employee_performance(employee_name, days)


@router.post("/outcome/{task_id}")
async def record_outcome(task_id: str, body: OutcomeRequest):
    return QAService().record_outcome(
        task_id,
        body.outcome_type,
        body.data,
        employee_name=body.employee_name,
        profile_id=body.profile_id,
    )


@router.get("/drift")
async def drift_all(db: Session = Depends(get_db)):
    return {"employees": QAService(db).get_drift_all()}


@router.get("/drift/{employee_name}")
async def drift_employee(employee_name: str, db: Session = Depends(get_db)):
    return QAService(db).get_drift_employee(employee_name)


@router.get("/soul/{employee_name}/updates")
async def soul_updates(employee_name: str, limit: int = 20):
    return {"updates": QAService().get_soul_updates(employee_name, limit=limit)}


@router.post("/soul/{employee_name}/apply")
async def apply_soul_update(employee_name: str, body: SoulUpdateRequest):
    return QAService().apply_finding_to_soul(
        employee_name,
        body.task_id,
        body.finding,
        anti_pattern=body.anti_pattern,
    )


@router.get("/trend")
async def quality_trend(days: int = Query(30, ge=7, le=90), db: Session = Depends(get_db)):
    return {"days": days, "series": QAService(db).quality_trend(days=days)}


@router.get("/export.csv")
async def export_qa_csv(days: int = Query(90, ge=7, le=365), db: Session = Depends(get_db)):
    csv_text = QAService(db).export_csv(days=days)
    return PlainTextResponse(
        csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=qa-export-{days}d.csv"},
    )


@router.get("/reputation/{employee_name}")
async def employee_reputation(employee_name: str):
    return QAService().get_reputation(employee_name)
