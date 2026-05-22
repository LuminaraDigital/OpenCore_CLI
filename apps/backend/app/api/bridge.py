"""LDX Token Bridge API — migration preparation (no mainnet)."""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.bridge_service import BridgeService

router = APIRouter(prefix="/bridge", tags=["bridge"])


class SnapshotGenerateBody(BaseModel):
    cutoff_date: Optional[date] = None


class SimulationBody(BaseModel):
    snapshot_id: str


class WalletRegisterBody(BaseModel):
    entity_id: str
    network: str = Field(pattern="^(bnb|ton)$")
    wallet_address: str


@router.post("/snapshot/generate")
async def generate_snapshot(
    body: SnapshotGenerateBody | None = None,
    db: Session = Depends(get_db),
):
    cutoff = body.cutoff_date if body else None
    return BridgeService(db).generate_snapshot(cutoff_date=cutoff)


@router.get("/snapshot/{snapshot_id}")
async def get_snapshot(snapshot_id: str, db: Session = Depends(get_db)):
    data = BridgeService(db).get_snapshot(snapshot_id)
    if not data:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return data


@router.post("/snapshot/{snapshot_id}/verify")
async def verify_snapshot(snapshot_id: str, db: Session = Depends(get_db)):
    if not BridgeService(db).get_snapshot(snapshot_id):
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return BridgeService(db).verify_snapshot(snapshot_id)


@router.get("/snapshot/{snapshot_id}/export")
async def export_snapshot(snapshot_id: str, db: Session = Depends(get_db)):
    try:
        csv_text = BridgeService(db).export_csv(snapshot_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Snapshot not found") from None
    return PlainTextResponse(
        csv_text,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="ldx-migration-{snapshot_id}.csv"'
        },
    )


@router.post("/simulation/run")
async def run_simulation(body: SimulationBody, db: Session = Depends(get_db)):
    try:
        return BridgeService(db).run_simulation(body.snapshot_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Snapshot not found") from None


@router.get("/wallets/status")
async def wallet_status(db: Session = Depends(get_db)):
    return BridgeService(db).wallet_status()


@router.post("/wallets/register")
async def register_wallet(body: WalletRegisterBody, db: Session = Depends(get_db)):
    try:
        return BridgeService(db).register_wallet(
            body.entity_id, body.network, body.wallet_address
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/readiness")
async def readiness(db: Session = Depends(get_db)):
    return BridgeService(db).readiness()


@router.get("/spec")
async def token_spec(db: Session = Depends(get_db)):
    return BridgeService(db).token_spec()


@router.get("/profile/{profile_id}")
async def profile_bridge(profile_id: str, db: Session = Depends(get_db)):
    return BridgeService(db).profile_allocation(profile_id)
