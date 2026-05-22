"""Report routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import GenerateReportRequest
from app.services.reports_service import ReportsService
from app.db import repositories as repo

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/weekly")
async def weekly_report(profile_id: Optional[str] = None, db: Session = Depends(get_db)):
    row = repo.latest_report(db, profile_id=profile_id)
    if not row:
        raise HTTPException(status_code=404, detail="No weekly report")
    return {
        "id": row.id,
        "profile_id": row.profile_id,
        "content_md": row.content_md,
        "created_at": row.created_at.isoformat(),
    }


@router.get("/history")
async def report_history(
    profile_id: Optional[str] = None,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    rows = repo.list_reports(db, profile_id=profile_id, limit=limit)
    return {
        "reports": [
            {
                "id": r.id,
                "profile_id": r.profile_id,
                "report_type": r.report_type,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/generate")
async def generate_report(body: GenerateReportRequest, db: Session = Depends(get_db)):
    svc = ReportsService(db)
    report = svc.generate_weekly(body.profile_id)
    return {"id": report.id, "profile_id": report.profile_id}


@router.get("/{report_id}/export")
async def export_report(
    report_id: str,
    format: str = "markdown",
    db: Session = Depends(get_db),
):
    svc = ReportsService(db)
    try:
        exported = svc.export_report(report_id, fmt=format)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if format == "markdown":
        return Response(
            content=exported["content"],
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{report_id}.md"'},
        )
    return exported
