"""Benchmark Intelligence Exchange — shared types."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional, Tuple

Trend = Literal["improving", "stable", "declining"]


@dataclass
class BenchmarkFilters:
    industry: Optional[str] = None
    location: Optional[str] = None
    business_size: Optional[str] = None
    date_range: Optional[Tuple[date, date]] = None
    min_data_points: int = 5


@dataclass
class BenchmarkResult:
    data_type: str
    metric_name: str
    percentile_25: float
    median: float
    percentile_75: float
    sample_size: int
    trend: Trend
    context: str
    last_updated: datetime

    def to_dict(self) -> Dict[str, Any]:
        return {
            "data_type": self.data_type,
            "metric_name": self.metric_name,
            "percentile_25": self.percentile_25,
            "median": self.median,
            "percentile_75": self.percentile_75,
            "sample_size": self.sample_size,
            "trend": self.trend,
            "context": self.context,
            "last_updated": self.last_updated.isoformat(),
        }


@dataclass
class MetricComparison:
    metric_name: str
    client_value: float
    peer_median: float
    peer_top_25: float
    gap: float
    gap_interpretation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric_name": self.metric_name,
            "client_value": self.client_value,
            "peer_median": self.peer_median,
            "peer_top_25": self.peer_top_25,
            "gap": self.gap,
            "gap_interpretation": self.gap_interpretation,
        }


@dataclass
class PeerComparison:
    overall_percentile: int
    metric_comparisons: List[MetricComparison] = field(default_factory=list)
    strengths: List[str] = field(default_factory=list)
    improvement_areas: List[str] = field(default_factory=list)
    recommended_focus: str = ""
    industry: str = ""
    location: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_percentile": self.overall_percentile,
            "metric_comparisons": [m.to_dict() for m in self.metric_comparisons],
            "strengths": self.strengths,
            "improvement_areas": self.improvement_areas,
            "recommended_focus": self.recommended_focus,
            "industry": self.industry,
            "location": self.location,
        }
