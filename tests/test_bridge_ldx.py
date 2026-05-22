"""LDX bridge — snapshot integrity, tampering detection, wallet validation."""

from __future__ import annotations

import json
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_BACKEND = _REPO / "apps" / "backend"
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))


@pytest.fixture
def db_session(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("LUMINARA_HOME", str(home))
    monkeypatch.setenv("HERMES_HOME", str(home / "hermes"))
    from app.db.session import get_session_factory, init_db

    init_db()
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()


def _seed_ledger(db_session, profile_id: str, deltas: list[int]) -> int:
    from app.db.models import LumaBalance, LumaLedgerRow

    total = 0
    bal = 0
    for d in deltas:
        bal += d
        if d > 0:
            total += d
        db_session.add(
            LumaLedgerRow(
                id=str(uuid.uuid4()),
                profile_id=profile_id,
                action="test_credit",
                credits_delta=d,
                balance_after=bal,
                metadata_json="{}",
                created_at=datetime.now(timezone.utc),
            )
        )
    db_session.merge(
        LumaBalance(profile_id=profile_id, balance=max(bal, 0), tier="bronze")
    )
    db_session.commit()
    return total


def test_snapshot_total_ldx_equals_positive_credits(db_session, monkeypatch, tmp_path):
    monkeypatch.setenv("LUMINARA_HOME", str(tmp_path / ".luminara"))
    expected = _seed_ledger(db_session, "client-a", [100, 50, -20, 30])
    _seed_ledger(db_session, "client-b", [200])

    from services.bridge.snapshot_service import SnapshotService

    snap = SnapshotService(db_session).generate_migration_snapshot()
    assert snap.total_ldx_to_mint == expected + 200
    assert snap.total_ldx_to_mint == sum(a.ldx_allocation for a in snap.allocation_breakdown)


def test_snapshot_tampering_detected(db_session, monkeypatch, tmp_path):
    lhome = tmp_path / ".luminara"
    monkeypatch.setenv("LUMINARA_HOME", str(lhome))
    _seed_ledger(db_session, "tamper-profile", [500])

    from services.bridge.snapshot_service import SnapshotService

    svc = SnapshotService(db_session)
    snap = svc.generate_migration_snapshot()
    assert svc.verify_snapshot(snap.snapshot_id) is True

    path = lhome / "bridge" / "snapshots" / f"{snap.snapshot_id}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["allocation_breakdown"][0]["ldx_allocation"] = 999999
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    assert svc.verify_snapshot(snap.snapshot_id) is False


def test_wallet_address_validation():
    from services.bridge.wallet_registry import validate_wallet_address

    assert validate_wallet_address(
        "bnb", "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb0"
    )
    assert validate_wallet_address(
        "ton", "UQCD39VS5jcptHL8vMjEXrzGaRcCVYto7Kbw6A676F3WHOa4"
    )
    assert not validate_wallet_address("bnb", "0xshort")
    assert not validate_wallet_address("bnb", "UQnotbnb")
    assert not validate_wallet_address("ton", "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb0")
    assert not validate_wallet_address("ton", "EQbad")


def test_register_wallet_rejects_invalid(db_session, monkeypatch):
    monkeypatch.setenv("LUMINARA_HOME", "/tmp/luminara-test")
    from services.bridge.wallet_registry import WalletRegistry

    reg = WalletRegistry(db_session)
    with pytest.raises(ValueError, match="Invalid"):
        reg.register_wallet("client-x", "bnb", "not-a-wallet")
