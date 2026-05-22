"""Tracking pixel and click redirect (openoutreach-style)."""

from __future__ import annotations

import base64

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from services.lead_gen.outreach_tracking import decode_token

router = APIRouter(prefix="/outreach/tracking", tags=["outreach-tracking"])

# 1×1 transparent GIF
_PIXEL_GIF = base64.b64decode(
    "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
)


@router.get("/open/{token}.png")
async def track_open(token: str, db: Session = Depends(get_db)):
    payload = decode_token(token.replace(".png", ""))
    if not payload:
        raise HTTPException(status_code=404, detail="Invalid token")
    from app.services.leads_service import LeadsService

    try:
        LeadsService(db).record_engagement(
            payload["l"],
            int(payload.get("s") or 1),
            "open",
        )
    except Exception:
        pass
    return Response(content=_PIXEL_GIF, media_type="image/gif")


@router.get("/click/{token}")
async def track_click(token: str, u: str, db: Session = Depends(get_db)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=404, detail="Invalid token")
    from app.services.leads_service import LeadsService

    try:
        LeadsService(db).record_engagement(
            payload["l"],
            int(payload.get("s") or 1),
            "click",
        )
    except Exception:
        pass
    if not u.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid destination")
    return RedirectResponse(url=u, status_code=302)
