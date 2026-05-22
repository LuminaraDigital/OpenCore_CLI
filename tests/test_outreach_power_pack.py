"""Outreach power-pack: spam, quality, reply-stop, tracking tokens."""

from __future__ import annotations

import pytest

from services.lead_gen.lead_metadata import dump_lead_meta, parse_lead_meta, record_engagement
from services.lead_gen.list_quality import score_lead_row
from services.lead_gen.outreach_tracking import decode_token, make_token
from services.lead_gen.reply_stop import cancel_followups_on_reply
from services.lead_gen.spam_checker import check_email_copy


def test_spam_checker_flags_click_here():
    r = check_email_copy("Hello", "Please click here for free money!!!")
    assert r["score"] < 70
    assert not r["ready_to_send"]


def test_list_quality_bulk_ready():
    row = score_lead_row(
        {
            "id": "1",
            "business_name": "Acme",
            "fit_score": 8,
            "industry": "legal",
            "website": "https://acme.com",
            "location": "Sydney",
            "campaign_id": "legal",
            "sequence_template_id": "legal",
            "email_draft": "Hi there",
            "suppressed": False,
        }
    )
    assert row["bulk_ready"] is True
    assert row["grade"] in ("A", "B")


def test_reply_stops_followups():
    meta = {
        "followup_schedule": [
            {"step_index": 2, "status": "pending"},
            {"step_index": 3, "status": "queued"},
        ]
    }
    cancel_followups_on_reply(meta)
    assert meta["sequence_stopped"] is True
    assert all(i["status"] == "cancelled" for i in meta["followup_schedule"])


def test_record_engagement_reply_triggers_stop():
    meta = parse_lead_meta(None)
    meta["followup_schedule"] = [{"step_index": 2, "status": "pending"}]
    record_engagement(meta, step_index=1, event_type="reply")  # type: ignore[arg-type]
    assert meta.get("sequence_stopped")


def test_tracking_token_roundtrip():
    tok = make_token(lead_id="lead-1", profile_id="default", step_index=1)
    payload = decode_token(tok)
    assert payload and payload["l"] == "lead-1"
