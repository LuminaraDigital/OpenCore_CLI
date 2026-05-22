"""Outreach AI layer: gaps, roles, copilot actions."""

import json
from unittest.mock import MagicMock

import pytest

from business_dna_schema.schema import BusinessDNA
from services.lead_gen.gap_scoring import compute_dna_lead_gaps, gaps_to_prompt_block
from services.lead_gen.models import LeadCandidate
from services.lead_gen.outreach_roles import get_outreach_role, merge_outreach_context


def test_merge_outreach_role_b2b():
    ctx = merge_outreach_context(role_id="b2b_sales", goal=None, example_messages=None)
    assert ctx["goal"]
    assert len(ctx["example_messages"]) >= 1


def test_gap_scoring_includes_ads_gap():
    dna = BusinessDNA.from_flat_dict(
        {
            "business_name": "Luminara Digital",
            "website": "https://example.com",
            "industry": "Marketing",
            "tone": "Professional",
        }
    )
    lead = LeadCandidate(
        business_name="Test Co",
        website="https://test.com",
        location="Melbourne",
        industry="dental",
        fit_score=8.0,
        fit_reasoning="Good fit",
    )

    class R:
        running_google_ads = False
        striking_gap = "No ads visible"
        gmb_rating = 4.8
        gmb_review_count = 100

    report = compute_dna_lead_gaps(lead, dna, R())
    block = gaps_to_prompt_block(report)
    assert "ads" in block.lower() or "Ads" in block
    assert report["composite_gap_score"] >= 5


def test_copilot_apply_sequence_pattern(monkeypatch):
    from app.services.copilot_outreach_actions import try_outreach_action

    monkeypatch.setenv("LUMINARA_TOOL_GUARD", "0")
    db = MagicMock()
    svc = MagicMock()
    svc.segment_leads.return_value = {
        "count": 2,
        "leads": [{"id": "l1"}, {"id": "l2"}],
    }
    svc.bulk_apply_sequence_template.return_value = {
        "applied": 2,
        "lead_ids": ["l1", "l2"],
        "errors": [],
        "template_id": "legal",
    }

    import app.services.leads_service as ls

    original = ls.LeadsService
    ls.LeadsService = MagicMock(return_value=svc)
    svc.campaign_analytics.return_value = {"lead_count": 2, "by_campaign": {}}
    try:
        reply = try_outreach_action(
            "Apply legal warm sequence to 12 leads",
            profile_id="default",
            db_session=db,
        )
    finally:
        ls.LeadsService = original

    assert reply is not None
    assert "legal" in reply.lower()
    assert "2" in reply
