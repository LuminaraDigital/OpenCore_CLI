"""Ghost monetisation metrics and tier catalog tests."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from services.ghost_cms.monetisation import (
    _member_paid_info,
    compute_churn,
    compute_revenue_metrics,
    format_weekly_telegram_report,
)
from services.ghost_cms.tiers import LUMINARA_TIER_CATALOG, ensure_luminara_tiers


def test_catalog_has_three_tiers():
    names = {t["name"] for t in LUMINARA_TIER_CATALOG}
    assert "Free Member" in names
    assert "Luminara Insider" in names
    assert "Agency Partner" in names
    insider = next(t for t in LUMINARA_TIER_CATALOG if t["slug"] == "insider")
    assert insider["monthly_price"] == 2900


def test_member_paid_info_active_sub():
    member = {
        "email": "p@example.com",
        "subscriptions": [{"status": "active", "amount": 2900, "tier": {"name": "Insider"}}],
    }
    paid, cents, label = _member_paid_info(member)
    assert paid is True
    assert cents == 2900
    assert "Insider" in label


def test_compute_revenue_metrics():
    members = [
        {"email": "a@x.com", "subscriptions": []},
        {
            "email": "b@x.com",
            "subscriptions": [{"status": "active", "amount": 2900}],
        },
    ]
    m = compute_revenue_metrics(members)
    assert m["free_members"] == 1
    assert m["paid_members"] == 1
    assert m["mrr_aud"] == 29.0


def test_churn_from_snapshots(tmp_path, monkeypatch):
    path = tmp_path / "snapshots.jsonl"
    monkeypatch.setattr(
        "services.ghost_cms.monetisation.SNAPSHOT_PATH",
        lambda: path,
    )
    path.write_text(
        json.dumps({"paid_emails": ["old@x.com"], "mrr_aud": 29}) + "\n"
        + json.dumps({"paid_emails": ["old@x.com", "new@x.com"], "mrr_aud": 58}) + "\n",
        encoding="utf-8",
    )
    metrics = {
        "paid_member_emails": ["new@x.com"],
        "mrr_aud": 29,
    }
    churn = compute_churn(metrics)
    assert churn["churned_7d"] >= 1
    assert churn["new_paid_7d"] >= 0


def test_format_report():
    text = format_weekly_telegram_report(
        {"total_members": 10, "free_members": 8, "paid_members": 2, "mrr_aud": 58.0, "arr_aud": 696},
        {"new_paid_7d": 1, "churned_7d": 0},
    )
    assert "MRR" in text
    assert "58" in text


@patch("services.ghost_cms.tiers.GhostCmsClient")
def test_ensure_tiers_skips_existing(mock_cls):
    client = MagicMock()
    mock_cls.return_value = client
    client.list_tiers.return_value = {
        "tiers": [
            {"id": "1", "name": "Luminara Insider"},
            {"id": "2", "name": "Agency Partner"},
        ]
    }
    out = ensure_luminara_tiers(client)
    assert "Luminara Insider" in out["skipped"]
    client.create_tier.assert_not_called()


@patch("services.ghost_cms.tiers.GhostCmsClient")
def test_ensure_tiers_creates_missing(mock_cls):
    client = MagicMock()
    mock_cls.return_value = client
    client.list_tiers.return_value = {"tiers": []}
    out = ensure_luminara_tiers(client)
    assert out["created"]
    assert client.create_tier.call_count == 2
