"""Marketing Intelligence Engine tests (mock fixtures, no network)."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from business_dna_schema.schema import BusinessDNA
from services.marketing_intelligence.action_queue import ActionQueueBuilder
from services.marketing_intelligence.analysers.ads_waste_detector import AdsWasteDetector
from services.marketing_intelligence.analysers.traffic_analyser import TrafficAnalyser
from services.marketing_intelligence.connector_repository import get_connector_snapshot
from services.marketing_intelligence.fixtures.mock_ads import MOCK_ADS_DATA
from services.marketing_intelligence.fixtures.mock_ga4 import MOCK_GA4_DATA
from services.marketing_intelligence.report_writer import write_weekly_report


def test_connector_snapshot_uses_fixtures_in_demo_mode():
    snap = get_connector_snapshot("demo-profile", demo_mode=True)
    assert snap["ga4"]["sessions"]["current"] == MOCK_GA4_DATA["sessions"]["current"]
    assert snap["google_ads"]["spend_aud"] == MOCK_ADS_DATA["spend_aud"]


def test_traffic_analyser_flags_organic_drop():
    findings_data, unified = TrafficAnalyser().analyse(MOCK_GA4_DATA)
    assert any(a.change_percent <= -15 for a in findings_data.anomalies) or unified
    assert findings_data.summary


def test_ads_waste_detector_flags_high_spend_zero_conv():
    ads_findings, unified = AdsWasteDetector().analyse(MOCK_ADS_DATA)
    assert ads_findings.wasted_spend_aud > 0
    assert any(k["conversions"] == 0 and k["spend"] > 50 for k in ads_findings.top_wasted_keywords)
    assert unified


def test_action_queue_sorts_quick_wins_high_impact():
    from services.marketing_intelligence.models import UnifiedFinding

    dna = BusinessDNA.model_validate(
        {
            "profile_id": "p1",
            "identity": {
                "business_name": "Acme",
                "website": "https://example.com",
                "industry": "Marketing",
            },
        }
    )
    findings = [
        UnifiedFinding(
            source="google_ads",
            category="waste",
            title="Pause waste keywords",
            summary="Save spend",
            detail="Pause 3 keywords",
            impact_score=90.0,
            metrics={"wasted_spend_aud": 180},
        ),
        UnifiedFinding(
            source="gsc",
            category="quick_win",
            title="Fix meta title",
            summary="CTR low",
            detail="Update title",
            impact_score=70.0,
        ),
    ]
    actions = ActionQueueBuilder().build_from_findings(findings, dna)
    assert actions[0].priority_score >= actions[-1].priority_score


def test_report_writer_plain_english_sections():
    dna = BusinessDNA.model_validate(
        {
            "profile_id": "p1",
            "identity": {
                "business_name": "Acme",
                "website": "https://example.com",
                "industry": "Marketing",
            },
        }
    )
    md = write_weekly_report(findings=[], actions=[], business_dna=dna, anomalies=[], drafts=[])
    assert "Marketing Intelligence Report" in md
    assert "What Changed This Week" in md
    assert "Action Queue" in md


@patch(
    "services.marketing_intelligence.engine.WebsiteOpportunityScanner.scan",
    return_value=(None, []),
)
@patch("services.marketing_intelligence.engine.any_connector_connected", return_value=True)
def test_engine_run_weekly_analysis_demo(_connected, _scan, tmp_path, monkeypatch):
    from services import business_dna_service as dna_svc
    from services.marketing_intelligence.engine import MarketingIntelligenceEngine

    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))

    profile = BusinessDNA.model_validate(
        {
            "profile_id": "intel-test",
            "identity": {
                "business_name": "Test Co",
                "website": "https://example.com",
                "industry": "Agency",
            },
        }
    )
    dna_svc.create_profile(profile.model_dump())

    report = MarketingIntelligenceEngine(demo_mode=True).run_weekly_analysis("intel-test")
    assert report.markdown
    assert "Test Co" in report.markdown
    assert len(report.actions) >= 1

    cache = home / "intelligence" / "intel-test" / "last_run.json"
    assert cache.is_file()
    data = json.loads(cache.read_text())
    assert "anomalies" in data
