"""Client portal data — home metrics, LUMA credits, quests."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.auth import _session_from_header
from app.db.session import get_db
from app.services.client_auth_service import ClientAuthService
from app.services.provenance_service import ProvenanceService
from services.luma.luma_store import LumaStore
from services.luma.quest_service import QuestService

router = APIRouter(prefix="/client-portal", tags=["client-portal"])


class RedeemRequest(BaseModel):
    reward_key: str


class ReportRangeRequest(BaseModel):
    start_date: date
    end_date: date


@router.get("/home")
async def home_summary(
    session=Depends(_session_from_header),
    db: Session = Depends(get_db),
):
    from app.services.client_portal_service import ClientPortalService

    return ClientPortalService(db).home_summary(session.profile_id)


@router.get("/luma/balance")
async def luma_balance(session=Depends(_session_from_header), db: Session = Depends(get_db)):
    return LumaStore(db).get_balance(session.profile_id)


@router.get("/luma/ledger")
async def luma_ledger(
    session=Depends(_session_from_header),
    db: Session = Depends(get_db),
    limit: int = 50,
    kind: Optional[str] = None,
):
    return {
        "entries": LumaStore(db).list_ledger(session.profile_id, limit=limit, kind=kind)
    }


@router.get("/luma/quests")
async def luma_quests(session=Depends(_session_from_header), db: Session = Depends(get_db)):
    return {"quests": QuestService(db).list_quests(session.profile_id)}


@router.get("/luma/rewards")
async def luma_rewards(session=Depends(_session_from_header), db: Session = Depends(get_db)):
    return {"rewards": LumaStore(db).list_rewards(session.profile_id)}


@router.post("/luma/redeem")
async def luma_redeem(
    body: RedeemRequest,
    session=Depends(_session_from_header),
    db: Session = Depends(get_db),
):
    result = LumaStore(db).redeem(session.profile_id, body.reward_key)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "redeem_failed"))
    return result


@router.get("/luma/earning-opportunities")
async def earning_opportunities():
    from services.luma.quest_service import quest_definitions

    quick = [q for q in quest_definitions() if q["category"] == "quick"]
    weekly = [q for q in quest_definitions() if q["category"] == "weekly"]
    big = [q for q in quest_definitions() if q["category"] == "big"]
    return {"quick": quick, "weekly": weekly, "big": big}


@router.post("/provenance/verify")
async def verify_provenance(
    session=Depends(_session_from_header),
    db: Session = Depends(get_db),
):
    return ProvenanceService(db).verify(session.profile_id)


@router.post("/provenance/report")
async def generate_provenance_report(
    body: ReportRangeRequest,
    session=Depends(_session_from_header),
    db: Session = Depends(get_db),
):
    if body.end_date < body.start_date:
        raise HTTPException(status_code=400, detail="end_date must be >= start_date")
    return ProvenanceService(db).generate_report(
        session.profile_id, body.start_date, body.end_date
    )


@router.post("/seed-demo")
async def seed_demo(db: Session = Depends(get_db)):
    """Idempotent demo account for sales demos."""
    row = ClientAuthService(db).ensure_demo_account()
    return {"profile_id": row.profile_id, "email": row.email}
