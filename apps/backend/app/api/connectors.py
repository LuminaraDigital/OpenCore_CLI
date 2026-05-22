"""Marketing connector routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas import ConnectorConnectRequest, EmailConnectRequest, SyncRequest
from app.services.connectors_service import ConnectorsService

router = APIRouter(prefix="/connectors", tags=["connectors"])


def _profile_id_or_400(profile_id: str) -> str:
    if not profile_id:
        raise HTTPException(status_code=400, detail="profile_id required")
    return profile_id


@router.get("/status")
async def connector_status(profile_id: str, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return {"connectors": svc.status(_profile_id_or_400(profile_id))}


def _oauth_connect(svc: ConnectorsService, connector: str, body: ConnectorConnectRequest):
    try:
        return svc.initiate_oauth(connector, body.profile_id, body.redirect_uri)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ga4/connect")
async def connect_ga4(body: ConnectorConnectRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return _oauth_connect(svc, "ga4", body)


@router.post("/google-ads/connect")
async def connect_google_ads(body: ConnectorConnectRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return _oauth_connect(svc, "google_ads", body)


@router.post("/gsc/connect")
async def connect_gsc(body: ConnectorConnectRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return _oauth_connect(svc, "gsc", body)


@router.post("/gmail/connect")
async def connect_gmail(body: ConnectorConnectRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return _oauth_connect(svc, "gmail", body)


@router.get("/gmail/imap-status")
async def gmail_imap_status():
    """Test IMAP using LUMINARA_GMAIL_ADDRESS + app password from Settings."""
    from app.env_loader import load_home_env
    from services.lead_gen.gmail_imap import (
        apply_gmail_app_password_env,
        gmail_app_password_configured,
        test_imap_connection,
    )

    load_home_env(override=True)
    apply_gmail_app_password_env()
    if not gmail_app_password_configured():
        return {"configured": False, "ok": False}
    result = test_imap_connection()
    return {"configured": True, **result}


@router.post("/email/connect")
async def connect_email(body: EmailConnectRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return svc.connect_email(body.profile_id, body.platform, body.api_key)


@router.post("/sync")
async def sync_connectors(body: SyncRequest, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return svc.sync_all(body.profile_id)


@router.get("/last-sync")
async def last_sync(profile_id: str, db: Session = Depends(get_db)):
    svc = ConnectorsService(db)
    return svc.last_sync(_profile_id_or_400(profile_id))


@router.post("/oauth/callback")
async def oauth_callback(
    connector: str,
    code: str,
    state: str,
    profile_id: Optional[str] = None,
    db: Session = Depends(get_db),
):
    svc = ConnectorsService(db)
    result = svc.handle_oauth_callback(connector, code, state, profile_id=profile_id)
    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("error") or "OAuth callback failed",
        )
    return result


@router.delete("/{connector}")
async def revoke_connector(
    connector: str,
    profile_id: str,
    db: Session = Depends(get_db),
):
    svc = ConnectorsService(db)
    return svc.revoke(_profile_id_or_400(profile_id), connector)
