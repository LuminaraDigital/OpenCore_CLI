"""Hash-chain provenance integration tests."""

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


@pytest.fixture
def db_session():
    from app.db.session import get_session_factory, init_db

    init_db()
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.close()


def test_append_five_verify_then_detect_tamper_at_position(db_session):
    from app.db.models import ProvenanceChainRow
    from services.provenance.hash_chain import HashChain

    entity = "provenance-test-profile"
    chain = HashChain(db_session)
    record_types = [
        "task_created",
        "task_completed",
        "validation_verdict",
        "approval_resolved",
        "credit_awarded",
    ]
    for i, rt in enumerate(record_types):
        chain.append(
            rt,
            {"task_id": "t_prov_1", "step": i},
            entity,
        )

    ok = chain.verify_chain(entity)
    assert ok.valid is True
    assert ok.records_verified == 5
    assert ok.first_tampered_position is None

    row = (
        db_session.query(ProvenanceChainRow)
        .filter(
            ProvenanceChainRow.entity_id == entity,
            ProvenanceChainRow.chain_position == 2,
        )
        .one()
    )
    row.record_hash = "0" * 64
    db_session.commit()

    bad = chain.verify_chain(entity)
    assert bad.valid is False
    assert bad.first_tampered_position == 2
    assert "position 2" in bad.message.lower()


def test_get_proof_filters_task_records(db_session):
    from services.provenance.hash_chain import HashChain

    entity = "proof-profile"
    chain = HashChain(db_session)
    chain.append("task_created", {"task_id": "t_a"}, entity)
    chain.append("task_completed", {"task_id": "t_a"}, entity)
    chain.append("task_created", {"task_id": "t_b"}, entity)

    proof = chain.get_proof("t_a", entity_id=entity)
    assert len(proof.records) == 2
    assert proof.proof_hash
    assert proof.verification.valid is True


@pytest.fixture
def api_client():
    from app.db.session import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    init_db()
    with TestClient(app) as c:
        yield c


def test_provenance_api_verify_empty_chain(api_client):
    profile = "api-prov-empty"
    verify = api_client.get(f"/provenance/verify/{profile}")
    assert verify.status_code == 200
    data = verify.json()
    assert data["valid"] is True
    assert data["records_verified"] == 0


def test_provenance_api_after_db_append(api_client, db_session):
    from services.provenance.hash_chain import HashChain

    profile = "api-prov-filled"
    HashChain(db_session).append(
        "task_created", {"task_id": "t_api"}, profile
    )
    db_session.commit()

    chain = api_client.get(f"/provenance/chain/{profile}")
    assert chain.status_code == 200
    assert chain.json()["total"] >= 1

    verify = api_client.get(f"/provenance/verify/{profile}")
    assert verify.json()["valid"] is True
