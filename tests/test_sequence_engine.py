"""Sequence engine — branching, suppression, A/B, templates (no network)."""

from __future__ import annotations

from services.lead_gen.industry_templates import list_templates, match_template_for_industry
from services.lead_gen.lead_metadata import (
    dump_lead_meta,
    parse_lead_meta,
    record_engagement,
)
from services.lead_gen.sequence_engine import (
    apply_engagement_branching,
    assign_industry_campaign,
    build_template_sequence_payload,
    create_ab_test,
    evaluate_ab_winner,
    record_ab_metric,
    should_queue_lead,
)


def test_suppression_on_bounce():
    meta = {}
    record_engagement(meta, step_index=1, event_type="bounce")
    assert not should_queue_lead(meta)


def test_warm_branch_on_open():
    meta = {}
    record_engagement(meta, step_index=1, event_type="open")
    assert meta["engagement"]["warm_branch"] is True
    standard = [
        {"sequence_index": 2, "day_offset": 3, "subject": "s2", "body": "b2", "angle": "value_add"},
        {"sequence_index": 3, "day_offset": 7, "subject": "s3", "body": "b3", "angle": "new_pain"},
    ]
    warm = [
        {"sequence_index": 2, "day_offset": 2, "subject": "warm", "body": "warm body", "angle": "warm_follow"},
    ]
    resolved, branch = apply_engagement_branching(standard, meta, warm)
    assert branch == "warm"
    assert any(s.skipped for s in resolved) or len(resolved) >= 1


def test_industry_template_match():
    assert match_template_for_industry("Dental clinic") == "dental"
    assert match_template_for_industry("HVAC services") == "trades"
    assert len(list_templates()) >= 5


def test_build_template_payload():
    meta = {}
    payload = build_template_sequence_payload(
        "dental",
        business_name="Harbour Dental",
        industry="Dental",
        location="Box Hill",
        meta=meta,
    )
    assert payload["template_id"] == "dental"
    assert payload["sequence"][0]["type"] == "initial"
    assert len(payload["initial_subjects"]) >= 1


def test_ab_test_winner():
    cfg = create_ab_test("prof-1", ["a", "b", "c", "d"], variant_a_template="trades", variant_b_template="legal")
    for _ in range(6):
        record_ab_metric(cfg.test_id, "A", "sent")
        record_ab_metric(cfg.test_id, "A", "opened")
    for _ in range(6):
        record_ab_metric(cfg.test_id, "B", "sent")
    result = evaluate_ab_winner(cfg.test_id, min_sends=5)
    assert result["ready"] is True
    assert result["winner"] == "A"


def test_assign_industry_campaign():
    assert assign_industry_campaign("Restaurant") == "lumi-hospitality-starter"


def test_meta_roundtrip():
    meta = parse_lead_meta(dump_lead_meta({"industry": "Legal", "campaign_id": "lumi-legal-starter"}))
    assert meta["campaign_id"] == "lumi-legal-starter"
