"""MixtureOfAgents email ensemble — three variants + aggregator reasoning."""

from __future__ import annotations

import os

import pytest

from services.lead_gen.models import LeadCandidate
from services.swarms.marketing_workflows import generate_best_email_draft


@pytest.fixture
def profile_env(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("LUMINARA_SWARM_MOCK", "1")


@pytest.fixture
def mock_lead():
    return LeadCandidate(
        business_name="Harbour Dental",
        website="https://harbourdental.example",
        location="Melbourne VIC",
        industry="Dental",
        fit_score=8.2,
        fit_reasoning="Strong ICP match; weak local SEO signals.",
    )


@pytest.fixture
def mock_dna():
    from business_dna_schema.schema import BusinessDNA

    return BusinessDNA.model_validate(
        {
            "profile_id": "swarm-test",
            "identity": {
                "business_name": "Luminara Digital",
                "website": "https://luminaradigital.io",
                "industry": "Marketing",
            },
            "services": {
                "flagship_offer": "AI-powered growth retainer",
            },
        }
    )


def test_moa_email_ensemble_three_variants_and_selection(
    profile_env, mock_lead, mock_dna
):
    assert os.environ.get("LUMINARA_SWARM_MOCK") == "1"
    result = generate_best_email_draft(mock_lead, mock_dna, profile_id="swarm-test")

    assert len(result.variants) == 3
    assert result.variant_labels == ["pain-point", "opportunity", "social-proof"]
    assert result.selected is not None
    assert result.aggregator_reasoning
    assert "opportunity" in result.aggregator_reasoning.lower()

    for label, draft in zip(result.variant_labels, result.variants):
        assert draft.body_markdown
        assert draft.subject_variants
        assert label in (draft.prompt_used or "")


def test_moa_via_api(profile_env, mock_lead, mock_dna):
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    r = client.post(
        "/swarms/draft-email",
        json={
            "profile_id": "swarm-test",
            "lead": {
                "business_name": mock_lead.business_name,
                "website": mock_lead.website,
                "location": mock_lead.location,
                "industry": mock_lead.industry,
                "fit_score": mock_lead.fit_score,
                "fit_reasoning": mock_lead.fit_reasoning,
            },
            "business_dna": mock_dna.model_dump(mode="json"),
        },
    )
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    import time

    j = None
    for _ in range(80):
        j = client.get(f"/swarms/job/{job_id}").json()
        if j["status"] in ("completed", "failed"):
            break
        time.sleep(0.05)
    assert j["status"] == "completed"
    res = j["result"]
    assert len(res["variants"]) == 3
    assert res["aggregator_reasoning"]
