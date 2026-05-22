"""Business DNA routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import BusinessDnaSaveRequest
from app.services.business_dna_api import BusinessDnaApiService

router = APIRouter(prefix="/business-dna", tags=["business-dna"])


@router.post("/save")
async def save_profile(body: BusinessDnaSaveRequest, db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    return svc.save(body.data, profile_id=body.profile_id)


@router.get("/{profile_id}")
async def get_profile(profile_id: str, db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    try:
        return svc.load(profile_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("")
async def list_profiles(db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    return {"profiles": svc.list_all()}


@router.post("/{profile_id}/ingest-memory")
async def ingest_memory(profile_id: str, db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    try:
        return svc.ingest_memory(profile_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{profile_id}/icp-summary")
async def icp_summary(profile_id: str, db: Session = Depends(get_db)):
    svc = BusinessDnaApiService(db)
    try:
        return {"profile_id": profile_id, "summary": svc.icp_summary(profile_id)}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
