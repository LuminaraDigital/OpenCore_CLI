"""Provenance hash-chain API."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.provenance_service import ProvenanceService

router = APIRouter(prefix="/provenance", tags=["provenance"])


class ReportRequest(BaseModel):
    start_date: date
    end_date: date


@router.get("/chain/{profile_id}")
async def get_chain(
    profile_id: str,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    return ProvenanceService(db).get_chain(profile_id, limit=limit, offset=offset)


@router.get("/verify/{profile_id}")
async def verify_chain(profile_id: str, db: Session = Depends(get_db)):
    return ProvenanceService(db).verify(profile_id)


@router.get("/task/{task_id}")
async def task_records(
    task_id: str,
    profile_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    data = ProvenanceService(db).get_task_records(task_id, profile_id)
    if not data.get("records"):
        raise HTTPException(status_code=404, detail="No provenance records for task")
    return data


@router.get("/proof/{task_id}")
async def task_proof(
    task_id: str,
    profile_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return ProvenanceService(db).get_task_proof(task_id, profile_id)


@router.post("/report/{profile_id}")
async def generate_report(
    profile_id: str,
    body: ReportRequest,
    db: Session = Depends(get_db),
):
    if body.end_date < body.start_date:
        raise HTTPException(status_code=400, detail="end_date must be >= start_date")
    return ProvenanceService(db).generate_report(profile_id, body.start_date, body.end_date)


@router.get("/report/{profile_id}/latest")
async def latest_report(profile_id: str):
    from services.provenance.provenance_report import load_latest_report

    data = load_latest_report(profile_id)
    if not data:
        raise HTTPException(status_code=404, detail="No report generated yet")
    return data


@router.get("/report/{profile_id}/latest/download")
async def download_latest_report(profile_id: str):
    from services.provenance.provenance_report import load_latest_report

    data = load_latest_report(profile_id)
    if not data:
        raise HTTPException(status_code=404, detail="No report generated yet")
    return PlainTextResponse(
        data.get("markdown", ""),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="provenance-{profile_id}.md"'
        },
    )
