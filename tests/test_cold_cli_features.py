"""cold-cli inspired outreach features."""

from __future__ import annotations

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from services.lead_gen.blacklist import add_to_blacklist, is_blacklisted, list_blacklist
from services.lead_gen.eager_schedule import build_eager_schedule
from services.lead_gen.reply_stop import cancel_followups_on_domain_reply, cancel_followups_on_reply
from services.lead_gen.send_window import is_send_day, next_send_slot
from services.lead_gen.template_placeholders import (
    extract_placeholders,
    render_with_placeholders,
    validate_template,
)


@pytest.fixture
def isolated_blacklist(tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    yield home


def test_template_placeholders():
    text = "Hi {{first_name}} at {{business_name}} in {location}"
    assert "first_name" in extract_placeholders(text)
    out = render_with_placeholders(
        text, business_name="Acme Co", industry="trades", location="Melbourne"
    )
    assert "Acme" in out
    assert "Melbourne" in out
    v = validate_template(text, required=["business_name"])
    assert v["valid"] is True


def test_send_days_weekend_off():
    sat = datetime(2026, 5, 16, 10, 0)  # Saturday
    assert is_send_day(sat, send_days="mon,tue,wed,thu,fri") is False
    mon = datetime(2026, 5, 18, 10, 0)
    assert is_send_day(mon, send_days="mon,tue,wed,thu,fri") is True


def test_eager_schedule_has_send_at():
    seq = [
        {"sequence_index": 1, "day_offset": 0, "subject": "Hi", "body": "x"},
        {"sequence_index": 2, "day_offset": 3, "subject": "Fu", "body": "y"},
    ]
    meta = {"schedule_timezone": "UTC", "send_days": "mon,tue,wed,thu,fri"}
    out = build_eager_schedule(seq, meta=meta, campaign={"send_days": "mon,tue,wed,thu,fri"})
    assert len(out) == 2
    assert out[0].get("send_at")
    assert out[1].get("send_at")


def test_domain_reply_stops_domain_peers():
    m1 = {"email": "a@acme.com", "stop_on_domain_reply": True, "followup_schedule": [{"status": "pending"}]}
    m2 = {"email": "b@acme.com", "stop_on_domain_reply": True, "followup_schedule": [{"status": "pending"}]}
    n = cancel_followups_on_domain_reply([m1, m2], reply_email="ceo@acme.com")
    assert n == 2
    assert m1.get("sequence_stopped")
    assert m2.get("sequence_stopped")


def test_blacklist_email_and_domain(isolated_blacklist):
    add_to_blacklist(email="bad@example.com", domain="blocked.io")
    assert is_blacklisted(email="bad@example.com")
    assert is_blacklisted(email="other@blocked.io")
    bl = list_blacklist()
    assert "bad@example.com" in bl["emails"]


@patch("services.lead_gen.domain_doctor._dns_query")
def test_domain_doctor_grading(mock_dns):
    mock_dns.side_effect = lambda name, rtype, **kw: (
        ["10 mail.example.com"] if rtype == 15 else ["v=spf1 include:_spf.google.com"]
    )
    from services.lead_gen.domain_doctor import check_domain

    report = check_domain("example.com")
    assert report["grade"] in ("A", "B", "C", "D")
    assert "checks" in report
