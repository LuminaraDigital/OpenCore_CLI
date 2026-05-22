"""Client portal auth tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_BACKEND = _REPO / "apps" / "backend"
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

bcrypt = pytest.importorskip("bcrypt")

from services.auth.client_auth import (  # noqa: E402
    create_token,
    hash_password,
    verify_password,
    verify_token,
)
from services.auth.keychain_secret import get_jwt_secret  # noqa: E402


def test_password_hash_roundtrip():
    h = hash_password("test-password-123")
    assert verify_password("test-password-123", h)
    assert not verify_password("wrong", h)


def test_jwt_create_and_verify():
    from services.auth.client_auth import ClientSession

    secret = get_jwt_secret()
    assert len(secret) >= 16
    session = ClientSession(
        client_id="c1",
        email="a@b.com",
        profile_id="melbourne-allied-health",
        business_name="Demo Co",
    )
    token = create_token(session)
    restored = verify_token(token)
    assert restored is not None
    assert restored.profile_id == "melbourne-allied-health"


@pytest.fixture
def api_client():
    from app.db.session import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    init_db()
    with TestClient(app) as c:
        yield c


def test_demo_login_api(api_client):
    from app.services.client_auth_service import DEMO_EMAIL, DEMO_PASSWORD

    api_client.post("/client-portal/seed-demo")
    r = api_client.post("/auth/login", json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD})
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    assert data["token"]
    assert data["session"]["profile_id"] == "melbourne-allied-health"
