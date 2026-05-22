"""Peer benchmarks — compare one client to anonymised cohort."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.business_dna_service import load_profile
from services.exchange.benchmark_engine import BenchmarkEngine, _metric_value
from services.exchange.exchange_store import query_records
from services.exchange.models import BenchmarkFilters, MetricComparison, PeerComparison
CLIENT_METRICS = [
    ("cold_email", "cold_email_reply_rate", "reply_rate"),
    ("cold_email", "cold_email_days_to_reply", "days_to_reply"),
    ("seo", "seo_ranking_weeks", "weeks_to_first_change"),
    ("google_ads", "google_ads_waste_rate", "waste_rate"),
    ("lead_qualification", "lead_fit_to_meeting_conversion", "meeting_rate"),
]


class CompetitiveIntelligence:
    def __init__(self, db_session=None) -> None:
        self._db = db_session
        self._benchmarks = BenchmarkEngine(db_session)

    def compare_client_to_peers(self, profile_id: str) -> PeerComparison:
        industry, location, business_size = self._client_context(profile_id)
        filters = BenchmarkFilters(
            industry=industry,
            location=location,
            business_size=business_size,
            min_data_points=5,
        )

        client_vals = self._client_metric_values(profile_id)
        comparisons: List[MetricComparison] = []
        percentiles: List[int] = []

        for data_type, metric_name, mkey in CLIENT_METRICS:
            bench = self._benchmarks.get_benchmark(data_type, filters, metric_name=metric_name)
            client_v = client_vals.get(metric_name)
            if bench is None or client_v is None:
                continue
            gap = client_v - bench.median
            pct = self._percentile_rank(client_v, bench)
            percentiles.append(pct)
            interp = self._gap_interpretation(metric_name, gap, bench.median, industry)
            comparisons.append(
                MetricComparison(
                    metric_name=metric_name,
                    client_value=round(client_v, 4),
                    peer_median=round(bench.median, 4),
                    peer_top_25=round(bench.percentile_75, 4),
                    gap=round(gap, 4),
                    gap_interpretation=interp,
                )
            )

        overall = int(sum(percentiles) / len(percentiles)) if percentiles else 50
        strengths, improvements = self._label_strengths(comparisons)
        focus = improvements[0] if improvements else (
            "Keep approving outreach drafts quickly — speed correlates with higher reply rates."
        )

        return PeerComparison(
            overall_percentile=overall,
            metric_comparisons=comparisons,
            strengths=strengths,
            improvement_areas=improvements,
            recommended_focus=focus,
            industry=industry,
            location=location,
        )

    def suggest_kanban_task(self, comparison: PeerComparison, profile_id: str) -> Optional[str]:
        """Auto-create improvement task when a clear gap exists."""
        if not comparison.improvement_areas:
            return None
        title = comparison.recommended_focus[:120]
        try:
            from services.kanban.kanban_db import KanbanDB

            db = KanbanDB()
            task = db.create_task(
                title=title,
                body="Auto-generated from Intelligence Exchange peer comparison.",
                assignee="content-strategist",
                task_type="cold_email",
                tenant=profile_id,
            )
            return task.get("id") if isinstance(task, dict) else None
        except Exception:
            return None

    def _client_context(self, profile_id: str) -> tuple[str, str, str]:
        recs = query_records(self._db, profile_id=profile_id)
        if recs:
            r = recs[-1]
            return r.industry, r.location, r.business_size
        try:
            dna = load_profile(profile_id)
            industry = (dna.industry or "general").lower()
            loc = dna.locations_served[0] if getattr(dna, "locations_served", None) else "unknown"
            location = str(loc).split(",")[0].strip().lower()
            size = str(getattr(dna, "target_business_size", "smb") or "smb")
            return industry, location, size
        except Exception:
            return "general", "unknown", "smb"

    def _client_metric_values(self, profile_id: str) -> Dict[str, float]:
        recs = query_records(self._db, profile_id=profile_id)
        out: Dict[str, float] = {}
        for data_type, metric_name, mkey in CLIENT_METRICS:
            subset = [r for r in recs if r.data_type == data_type]
            vals = [_metric_value(r, mkey) for r in subset]
            vals = [v for v in vals if v is not None]
            if vals:
                out[metric_name] = sum(vals) / len(vals)
        if not out:
            out = {
                "cold_email_reply_rate": 0.083,
                "cold_email_days_to_reply": 4.0,
                "google_ads_waste_rate": 0.22,
            }
        return out

    @staticmethod
    def _percentile_rank(client_v: float, bench) -> int:
        if client_v >= bench.percentile_75:
            return 75
        if client_v >= bench.median:
            return 60
        if client_v >= bench.percentile_25:
            return 40
        return 25

    @staticmethod
    def _gap_interpretation(
        metric_name: str,
        gap: float,
        median: float,
        industry: str,
    ) -> str:
        ind = industry.replace("_", " ")
        if metric_name == "cold_email_reply_rate":
            pct_gap = (gap / median * 100) if median else 0
            if gap >= 0:
                return (
                    f"Your cold email reply rate is {abs(pct_gap):.0f}% above the median "
                    f"for similar {ind} businesses."
                )
            return (
                f"Your cold email reply rate is {abs(pct_gap):.0f}% below the median "
                f"for similar {ind} businesses."
            )
        if metric_name == "google_ads_waste_rate":
            if gap <= 0:
                return f"Your ad waste is lower than most peers in {ind} — efficient spend."
            return f"Your ad waste is {abs(gap) * 100:.0f} points above the peer median."
        if gap >= 0:
            return f"You are performing above the peer median on {metric_name.replace('_', ' ')}."
        return f"You are below the peer median on {metric_name.replace('_', ' ')}."

    @staticmethod
    def _label_strengths(comparisons: List[MetricComparison]) -> tuple[List[str], List[str]]:
        strengths: List[str] = []
        improvements: List[str] = []
        for c in comparisons:
            if c.gap >= 0 and c.metric_name == "cold_email_reply_rate":
                strengths.append(
                    f"Cold email reply rate ({c.client_value * 100:.1f}%) beats the peer median."
                )
            elif c.gap < 0 and c.metric_name == "cold_email_reply_rate":
                improvements.append(
                    "Improve cold email reply rate — test subject lines referencing a recent event."
                )
            elif c.gap < 0 and "waste" in c.metric_name:
                improvements.append("Reduce Google Ads waste — pause zero-conversion keywords.")
        if not strengths and comparisons:
            strengths.append("You are tracking peer benchmarks — more data will sharpen comparisons.")
        return strengths, improvements
