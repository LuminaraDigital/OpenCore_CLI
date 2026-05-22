"""Marketing Intelligence Engine — weekly orchestrator."""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from hermes_constants import get_hermes_home

from business_dna_schema.schema import BusinessDNA
from services import business_dna_service as dna_svc
from services.marketing_intelligence.action_queue import ActionQueueBuilder
from services.marketing_intelligence.analysers import (
    AdsWasteDetector,
    EmailPerformanceAnalyser,
    SearchVisibilityAnalyser,
    TrafficAnalyser,
    WebsiteOpportunityScanner,
)
from services.marketing_intelligence.connector_repository import (
    any_connector_connected,
    get_connector_snapshot,
)
from services.marketing_intelligence.draft_assets import DraftAssetGenerator
from services.marketing_intelligence.models import (
    Anomaly,
    UnifiedFinding,
    WeeklyReport,
)
from services.marketing_intelligence.report_writer import write_weekly_report

logger = logging.getLogger(__name__)

ANOMALY_THRESHOLD = 15.0


class MarketingIntelligenceEngine:
    def __init__(self, *, demo_mode: bool = False) -> None:
        self.demo_mode = demo_mode
        self._traffic = TrafficAnalyser()
        self._ads = AdsWasteDetector()
        self._search = SearchVisibilityAnalyser()
        self._email = EmailPerformanceAnalyser()
        self._website = WebsiteOpportunityScanner()
        self._queue = ActionQueueBuilder()
        self._drafts = DraftAssetGenerator()

    def run_weekly_analysis(self, profile_id: str) -> WeeklyReport:
        profile = dna_svc.load_profile(profile_id)
        snapshot = get_connector_snapshot(profile_id, demo_mode=self.demo_mode)
        use_website_fallback = not any_connector_connected(snapshot)

        traffic_result: Optional[Tuple[Any, List[UnifiedFinding]]] = None
        ads_result: Optional[Tuple[Any, List[UnifiedFinding]]] = None
        search_result: Optional[Tuple[Any, List[UnifiedFinding]]] = None
        email_result: Optional[Tuple[Any, List[UnifiedFinding]]] = None
        website_result: Optional[Tuple[Any, List[UnifiedFinding]]] = None

        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = {}
            if snapshot.get("ga4"):
                futures["traffic"] = pool.submit(self._traffic.analyse, snapshot["ga4"])
            if snapshot.get("google_ads"):
                futures["ads"] = pool.submit(self._ads.analyse, snapshot["google_ads"])
            if snapshot.get("gsc"):
                futures["search"] = pool.submit(self._search.analyse, snapshot["gsc"])
            if snapshot.get("email"):
                futures["email"] = pool.submit(self._email.analyse, snapshot["email"])
            if use_website_fallback and profile.identity.website:
                futures["website"] = pool.submit(
                    self._website.scan, profile.identity.website
                )

            for key, fut in futures.items():
                try:
                    result = fut.result(timeout=120)
                    if key == "traffic":
                        traffic_result = result
                    elif key == "ads":
                        ads_result = result
                    elif key == "search":
                        search_result = result
                    elif key == "email":
                        email_result = result
                    elif key == "website":
                        website_result = result
                except Exception as exc:
                    logger.warning("Analyser %s failed: %s", key, exc)

        findings: List[UnifiedFinding] = []
        anomalies: List[Anomaly] = []
        traffic_f, ads_f, search_f, email_f, website_f = None, None, None, None, None

        if traffic_result:
            traffic_f, tf = traffic_result
            findings.extend(tf)
            anomalies.extend(traffic_f.anomalies)
        if ads_result:
            ads_f, af = ads_result
            findings.extend(af)
        if search_result:
            search_f, sf = search_result
            findings.extend(sf)
        if email_result:
            email_f, ef = email_result
            findings.extend(ef)
        if website_result:
            website_f, wf = website_result
            findings.extend(wf)

        findings.sort(key=lambda f: f.impact_score, reverse=True)
        anomalies.extend(self._metric_anomalies(snapshot))

        actions = self._queue.build_from_findings(findings, profile)
        drafts, drafted_ids = self._drafts.draft_for_actions(actions, profile, limit=3)
        for d in drafts:
            for a in actions:
                if a.id == d.action_id:
                    a.draft_content = d.content
                    break
        actions = self._queue.attach_drafts(actions, drafted_ids)

        week_ending = date.today()
        markdown = write_weekly_report(
            findings=findings,
            actions=actions,
            business_dna=profile,
            anomalies=anomalies,
            drafts=drafts,
            week_ending=week_ending,
            traffic=traffic_f,
            ads=ads_f,
            search=search_f,
            email=email_f,
            website=website_f,
        )

        report = WeeklyReport(
            profile_id=profile_id,
            week_ending=week_ending,
            markdown=markdown,
            findings=findings,
            actions=actions,
            anomalies=anomalies,
            drafts=drafts,
            created_at=datetime.now(timezone.utc),
        )
        self._persist_cache(profile_id, report)
        return report

    def _metric_anomalies(self, snapshot: Dict[str, Any]) -> List[Anomaly]:
        extra: List[Anomaly] = []
        ga4 = snapshot.get("ga4") or {}
        for key, label in (("sessions", "Sessions"), ("users", "Users")):
            block = ga4.get(key, {})
            wow = block.get("wow_change")
            if wow is not None and abs(wow) >= ANOMALY_THRESHOLD:
                if not any(a.metric == label for a in extra):
                    extra.append(
                        Anomaly(
                            metric=label,
                            change_percent=wow,
                            direction="up" if wow > 0 else "down",
                            likely_cause="Week-on-week change in GA4",
                            source="ga4",
                        )
                    )
        return extra

    def _persist_cache(self, profile_id: str, report: WeeklyReport) -> None:
        path = get_hermes_home() / "intelligence" / profile_id / "last_run.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "profile_id": profile_id,
            "week_ending": report.week_ending.isoformat(),
            "created_at": report.created_at.isoformat(),
            "anomalies": [
                {
                    "metric": a.metric,
                    "change_percent": a.change_percent,
                    "direction": a.direction,
                    "likely_cause": a.likely_cause,
                    "source": a.source,
                }
                for a in report.anomalies
            ],
            "action_count": len(report.actions),
        }
        try:
            path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError as exc:
            logger.warning("Could not write intelligence cache: %s", exc)

    @staticmethod
    def load_cached_anomalies(profile_id: str) -> List[Dict[str, Any]]:
        path = get_hermes_home() / "intelligence" / profile_id / "last_run.json"
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data.get("anomalies", [])
        except (json.JSONDecodeError, OSError):
            return []
