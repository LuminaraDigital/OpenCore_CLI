"""Benchmark Intelligence Exchange API."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.exchange_service import ExchangeService

router = APIRouter(prefix="/exchange", tags=["exchange"])


@router.get("/records")
async def list_exchange_records(
    limit: int = 50,
    offset: int = 0,
    data_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return ExchangeService(db).list_records(limit=limit, offset=offset, data_type=data_type)


@router.get("/benchmarks")
async def get_benchmarks(
    data_type: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    business_size: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    return ExchangeService(db).get_benchmarks(
        data_type=data_type,
        industry=industry,
        location=location,
        business_size=business_size,
        start_date=start_date,
        end_date=end_date,
    )


@router.get("/compare/{profile_id}")
async def compare_profile(
    profile_id: str,
    create_task: bool = True,
    db: Session = Depends(get_db),
):
    return ExchangeService(db).compare(profile_id, create_task=create_task)


@router.get("/coverage")
async def coverage(db: Session = Depends(get_db)):
    return ExchangeService(db).coverage()


@router.post("/ingest/{task_id}")
async def ingest_task(
    task_id: str,
    profile_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    result = ExchangeService(db).ingest_task(task_id, profile_id=profile_id)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result)
    return result


@router.get("/quality")
async def quality(db: Session = Depends(get_db)):
    return ExchangeService(db).quality_distribution()


@router.get("/overview")
async def overview(db: Session = Depends(get_db)):
    return ExchangeService(db).overview()
