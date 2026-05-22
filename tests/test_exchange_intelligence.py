"""Intelligence Exchange — quality gate, privacy, peer comparison."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_BACKEND = _REPO / "apps" / "backend"
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from services.exchange.benchmark_engine import BenchmarkEngine
from services.exchange.data_ingestion import ExchangeDataIngestion
from services.exchange.exchange_store import save_record
from services.exchange.models import BenchmarkFilters
from services.exchange.competitive_intelligence import CompetitiveIntelligence
from services.luma.intelligence_exchange import ExchangeRecord, QA_INGEST_THRESHOLD
from services.qa.models import QAVerdict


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


def _verdict(score: float, task_id: str = "t-ex-1") -> QAVerdict:
    return QAVerdict(
        task_id=task_id,
        qa_score=score,
        original_validator_alignment=0.8,
        outcome_informed=False,
        drift_signal="stable",
        recommended_action="no_action",
        task_type="cold_email",
        employee_name="content-strategist",
    )


def _task():
    return {
        "id": "t-ex-1",
        "task_type": "cold_email",
        "tenant": "peer-test-profile",
        "result": "Subject: Quick question about your clinic\nHi there — noticed your new offer.",
        "metadata": {"industry": "healthcare", "location": "Melbourne"},
    }


def test_quality_gate_blocks_low_qa(db_session):
    ing = ExchangeDataIngestion(db_session)
    low = ing.ingest_after_qa(
        _verdict(QA_INGEST_THRESHOLD - 0.05),
        _task(),
        outcome={"replied": True},
    )
    assert low is None
    high = ing.ingest_after_qa(
        _verdict(QA_INGEST_THRESHOLD),
        _task(),
        outcome={"replied": True, "meeting_booked": False},
    )
    assert high is not None
    assert high.data_type == "cold_email"
    assert "reply_rate" in high.metrics


def test_benchmark_null_when_sample_below_five(db_session):
    ing = ExchangeDataIngestion(db_session)
    for i in range(3):
        v = _verdict(0.9, task_id=f"t-small-{i}")
        ing.ingest_after_qa(
            v,
            {**_task(), "id": f"t-small-{i}"},
            profile_id="rare-industry-x",
            outcome={"replied": i % 2 == 0},
        )
    engine = BenchmarkEngine(db_session)
    result = engine.get_benchmark(
        "cold_email",
        BenchmarkFilters(industry="rare-industry-x", location="unknown", min_data_points=5),
        metric_name="cold_email_reply_rate",
    )
    assert result is None


def test_benchmark_returns_when_sample_sufficient(db_session):
    industry = f"health-{uuid.uuid4().hex[:6]}"
    ing = ExchangeDataIngestion(db_session)
    for i in range(6):
        tid = f"t-bench-{i}"
        ing.ingest_after_qa(
            _verdict(0.85, task_id=tid),
            {**_task(), "id": tid, "metadata": {"industry": industry, "location": "melbourne"}},
            profile_id=f"p-{i}",
            outcome={"replied": i >= 2},
        )
    engine = BenchmarkEngine(db_session)
    result = engine.get_benchmark(
        "cold_email",
        BenchmarkFilters(industry=industry, location="melbourne", min_data_points=5),
        metric_name="cold_email_reply_rate",
    )
    assert result is not None
    assert result.sample_size >= 5
    assert 0 <= result.median <= 1


def test_peer_comparison_above_median_strength(db_session):
    industry = f"hc-{uuid.uuid4().hex[:6]}"
    profile_id = "client-top-performer"
    ing = ExchangeDataIngestion(db_session)
    for i in range(8):
        tid = f"t-peer-{i}"
        ing.ingest_after_qa(
            _verdict(0.88, task_id=tid),
            {
                "id": tid,
                "task_type": "cold_email",
                "tenant": f"other-{i}",
                "metadata": {"industry": industry, "location": "melbourne"},
            },
            profile_id=f"other-{i}",
            outcome={"replied": False},
        )
    save_record(
        db_session,
        ExchangeRecord(
            id=str(uuid.uuid4()),
            task_id="t-client-star",
            data_type="cold_email",
            tier="internal",
            qa_score=0.9,
            industry=industry,
            location="melbourne",
            business_size="smb",
            metrics={"reply_rate": 1.0, "meeting_rate": 0.0},
            provenance_hash="abc",
            profile_id=profile_id,
        ),
    )
    comp = CompetitiveIntelligence(db_session).compare_client_to_peers(profile_id)
    assert comp.metric_comparisons, "expected at least one metric comparison"
    reply = next(
        (m for m in comp.metric_comparisons if m.metric_name == "cold_email_reply_rate"),
        None,
    )
    assert reply is not None
    assert reply.client_value >= reply.peer_median
    assert comp.overall_percentile >= 50
    assert any("reply rate" in s.lower() for s in comp.strengths)


@pytest.fixture
def api_client():
    from app.db.session import init_db
    from app.main import app
    from fastapi.testclient import TestClient

    init_db()
    with TestClient(app) as c:
        yield c


def test_exchange_overview_api(api_client):
    r = api_client.get("/exchange/overview")
    assert r.status_code == 200
    assert "total_records" in r.json()
