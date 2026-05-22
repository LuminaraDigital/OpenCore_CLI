"""JWT client portal authentication (email + password)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt

from services.auth.keychain_secret import get_jwt_secret

try:
    import bcrypt
except ImportError:  # pragma: no cover
    bcrypt = None  # type: ignore

JWT_ALGORITHM = "HS256"
TOKEN_TTL_HOURS = 24


@dataclass
class ClientSession:
    client_id: str
    email: str
    profile_id: str
    business_name: str
    tier: str = "bronze"
    founding_client: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "client_id": self.client_id,
            "email": self.email,
            "profile_id": self.profile_id,
            "business_name": self.business_name,
            "tier": self.tier,
            "founding_client": self.founding_client,
        }


def hash_password(password: str) -> str:
    if bcrypt is None:
        raise RuntimeError("bcrypt is required for client auth (pip install bcrypt)")
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if bcrypt is None:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_token(session: ClientSession, *, hours: int = TOKEN_TTL_HOURS) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": session.client_id,
        "email": session.email,
        "profile_id": session.profile_id,
        "business_name": session.business_name,
        "tier": session.tier,
        "founding_client": session.founding_client,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=hours)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[ClientSession]:
    if not token or not token.strip():
        return None
    try:
        payload = jwt.decode(
            token.strip(),
            get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
        )
    except jwt.PyJWTError:
        return None
    client_id = payload.get("sub")
    if not client_id:
        return None
    return ClientSession(
        client_id=str(client_id),
        email=str(payload.get("email", "")),
        profile_id=str(payload.get("profile_id", "default")),
        business_name=str(payload.get("business_name", "Your Business")),
        tier=str(payload.get("tier", "bronze")),
        founding_client=bool(payload.get("founding_client", False)),
    )


def refresh_token(token: str) -> Optional[str]:
    session = verify_token(token)
    if not session:
        return None
    return create_token(session)
