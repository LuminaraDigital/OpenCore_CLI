"""Client portal JWT authentication."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.client_auth_service import ClientAuthService
from services.auth.client_auth import refresh_token, verify_token

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=6)


class RefreshRequest(BaseModel):
    token: str


def _session_from_header(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    session = verify_token(token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return session


@router.post("/login")
async def login(body: LoginRequest, db: Session = Depends(get_db)):
    result = ClientAuthService(db).login(body.email, body.password)
    if not result.get("success"):
        raise HTTPException(status_code=401, detail=result.get("error", "login_failed"))
    return result


@router.post("/refresh")
async def refresh(body: RefreshRequest):
    new_token = refresh_token(body.token)
    if not new_token:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    session = verify_token(new_token)
    return {"token": new_token, "session": session.to_dict() if session else {}}


@router.post("/logout")
async def logout():
    return {"success": True}


@router.get("/me")
async def me(session=Depends(_session_from_header)):
    return {"session": session.to_dict()}
