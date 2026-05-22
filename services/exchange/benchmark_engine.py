"""Aggregate exchange records into privacy-safe benchmarks."""

from __future__ import annotations

import statistics
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from services.exchange.exchange_store import query_records
from services.exchange.models import BenchmarkFilters, BenchmarkResult, Trend

METRIC_SPECS = [
    ("cold_email", "cold_email_reply_rate", "reply_rate"),
    ("cold_email", "cold_email_days_to_reply", "days_to_reply"),
    ("seo", "seo_ranking_weeks", "weeks_to_first_change"),
    ("google_ads", "google_ads_cpl_range", "cpl_bucket_numeric"),
    ("google_ads", "google_ads_waste_rate", "waste_rate"),
    ("lead_qualification", "lead_fit_to_meeting_conversion", "meeting_rate"),
]


def _cpl_to_numeric(bucket: str) -> Optional[float]:
    mapping = {"<$20": 15, "$20-50": 35, "$50-100": 75, "$100+": 120, "unknown": None}
    return mapping.get(bucket)


def _metric_value(record, metric_key: str) -> Optional[float]:
    m = record.metrics
    if metric_key == "reply_rate":
        return float(m.get("reply_rate", 0))
    if metric_key == "days_to_reply":
        v = m.get("days_to_reply")
        return float(v) if v is not None else None
    if metric_key == "weeks_to_first_change":
        return float(m.get("weeks_to_first_change", 0))
    if metric_key == "cpl_bucket_numeric":
        return _cpl_to_numeric(str(m.get("cpl_bucket", "unknown")))
    if metric_key == "waste_rate":
        return float(m.get("waste_rate", 0))
    if metric_key == "meeting_rate":
        if m.get("outcome") == "meeting":
            return 1.0
        if m.get("outcome") == "reply":
            return 0.5
        return float(m.get("meeting_rate", 0))
    return None


def _percentiles(values: List[float]) -> tuple[float, float, float]:
    if len(values) == 1:
        v = values[0]
        return v, v, v
    sorted_v = sorted(values)
    q1 = statistics.quantiles(sorted_v, n=4)[0] if len(sorted_v) >= 4 else sorted_v[0]
    med = statistics.median(sorted_v)
    q3 = statistics.quantiles(sorted_v, n=4)[2] if len(sorted_v) >= 4 else sorted_v[-1]
    return q1, med, q3


def _trend_for(values: List[float]) -> Trend:
    if len(values) < 4:
        return "stable"
    mid = len(values) // 2
    early = statistics.mean(values[:mid])
    late = statistics.mean(values[mid:])
    if late > early * 1.05:
        return "improving"
    if late < early * 0.95:
        return "declining"
    return "stable"


def _context_for(metric_name: str, median: float, industry: Optional[str], n: int) -> str:
    ind = f" for {industry}" if industry else ""
    if metric_name == "cold_email_reply_rate":
        pct = median * 100
        return (
            f"Across {n} anonymised campaigns{ind}, typical reply rate is about {pct:.1f}%."
        )
    if metric_name == "cold_email_days_to_reply":
        return f"Median time to first reply{ind} is {median:.0f} days (n={n})."
    if metric_name == "seo_ranking_weeks":
        return f"Pages often see first ranking movement in ~{median:.0f} weeks{ind}."
    if metric_name == "google_ads_waste_rate":
        return f"Median wasted ad spend share{ind} is about {median * 100:.0f}%."
    if metric_name == "lead_fit_to_meeting_conversion":
        return f"High-fit leads convert to meetings at roughly {median * 100:.0f}%{ind}."
    return f"Benchmark median{ind}: {median:.2f} (n={n})."


class BenchmarkEngine:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def get_benchmark(
        self,
        data_type: str,
        filters: BenchmarkFilters,
        metric_name: Optional[str] = None,
    ) -> Optional[BenchmarkResult]:
        spec = next((s for s in METRIC_SPECS if s[0] == data_type and (not metric_name or s[1] == metric_name)), None)
        if not spec:
            spec = next((s for s in METRIC_SPECS if s[0] == data_type), None)
        if not spec:
            return None
        _, mname, mkey = spec

        date_start = date_end = None
        if filters.date_range:
            date_start = datetime.combine(filters.date_range[0], datetime.min.time()).replace(
                tzinfo=timezone.utc
            )
            date_end = datetime.combine(filters.date_range[1], datetime.max.time()).replace(
                tzinfo=timezone.utc
            )

        records = query_records(
            self._db,
            data_type=data_type,
            industry=filters.industry,
            location=filters.location,
            business_size=filters.business_size,
            date_start=date_start,
            date_end=date_end,
        )

        values: List[float] = []
        for rec in records:
            v = _metric_value(rec, mkey)
            if v is not None:
                values.append(v)

        if len(values) < filters.min_data_points:
            return None

        p25, med, p75 = _percentiles(values)
        trend = _trend_for(values)
        ctx = _context_for(mname, med, filters.industry, len(values))

        return BenchmarkResult(
            data_type=data_type,
            metric_name=mname,
            percentile_25=p25,
            median=med,
            percentile_75=p75,
            sample_size=len(values),
            trend=trend,
            context=ctx,
            last_updated=datetime.now(timezone.utc),
        )

    def list_benchmarks(
        self,
        filters: BenchmarkFilters,
        data_type: Optional[str] = None,
    ) -> List[BenchmarkResult]:
        out: List[BenchmarkResult] = []
        for spec in METRIC_SPECS:
            if data_type and spec[0] != data_type:
                continue
            b = self.get_benchmark(spec[0], filters, metric_name=spec[1])
            if b:
                out.append(b)
        return out
