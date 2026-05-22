"""Client account CRUD + login for the LUMA Client Portal."""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.db.models import ClientAccount
from services.auth.client_auth import (
    ClientSession,
    create_token,
    hash_password,
    verify_password,
)
from services.luma.luma_store import LumaStore


DEMO_EMAIL = "demo@melbournealliedhealth.com.au"
DEMO_PASSWORD = "LuminaraDemo2026!"
DEMO_PROFILE = "melbourne-allied-health"


class ClientAuthService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_demo_account(self) -> ClientAccount:
        row = (
            self.db.query(ClientAccount)
            .filter(ClientAccount.email == DEMO_EMAIL.lower())
            .first()
        )
        if row:
            return row
        row = ClientAccount(
            id=str(uuid.uuid4()),
            email=DEMO_EMAIL.lower(),
            password_hash=hash_password(DEMO_PASSWORD),
            profile_id=DEMO_PROFILE,
            business_name="Melbourne Allied Health",
            tier="gold",
            founding_client=True,
        )
        self.db.add(row)
        self.db.commit()
        store = LumaStore(self.db)
        store.seed_demo_progress(DEMO_PROFILE)
        return row

    def register(
        self,
        email: str,
        password: str,
        profile_id: str,
        business_name: str,
    ) -> Dict[str, Any]:
        existing = (
            self.db.query(ClientAccount)
            .filter(ClientAccount.email == email.lower().strip())
            .first()
        )
        if existing:
            return {"success": False, "error": "email_taken"}
        row = ClientAccount(
            id=str(uuid.uuid4()),
            email=email.lower().strip(),
            password_hash=hash_password(password),
            profile_id=profile_id,
            business_name=business_name,
        )
        self.db.add(row)
        self.db.commit()
        return {"success": True, "client_id": row.id}

    def login(self, email: str, password: str) -> Dict[str, Any]:
        if email.lower().strip() == DEMO_EMAIL.lower():
            self.ensure_demo_account()
        row = (
            self.db.query(ClientAccount)
            .filter(ClientAccount.email == email.lower().strip())
            .first()
        )
        if not row or not verify_password(password, row.password_hash):
            return {"success": False, "error": "invalid_credentials"}
        session = self._session_from_row(row)
        token = create_token(session)
        return {
            "success": True,
            "token": token,
            "session": session.to_dict(),
        }

    def get_by_profile(self, profile_id: str) -> Optional[ClientAccount]:
        return (
            self.db.query(ClientAccount)
            .filter(ClientAccount.profile_id == profile_id)
            .first()
        )

    @staticmethod
    def _session_from_row(row: ClientAccount) -> ClientSession:
        return ClientSession(
            client_id=row.id,
            email=row.email,
            profile_id=row.profile_id,
            business_name=row.business_name or "Your Business",
            tier=row.tier or "bronze",
            founding_client=bool(row.founding_client),
        )
