"""Intelligence Exchange foundation — tiers and record model (Phase 20 / 24)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Literal, Optional

ExchangeTier = Literal["internal", "agency", "marketplace"]
DataType = Literal[
    "cold_email",
    "seo",
    "google_ads",
    "lead_qualification",
]

QA_INGEST_THRESHOLD = 0.7


class ExchangeTierLevel(str, Enum):
    INTERNAL = "internal"
    AGENCY = "agency"
    MARKETPLACE = "marketplace"


@dataclass
class ExchangeRecord:
    """Anonymised marketing intelligence unit in the exchange."""

    id: str
    task_id: str
    data_type: str
    tier: ExchangeTier
    qa_score: float
    industry: str
    location: str
    business_size: str
    metrics: Dict[str, Any]
    provenance_hash: str
    profile_id: str  # internal lineage only; never exposed in agency aggregates
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "data_type": self.data_type,
            "tier": self.tier,
            "qa_score": self.qa_score,
            "industry": self.industry,
            "location": self.location,
            "business_size": self.business_size,
            "metrics": self.metrics,
            "provenance_hash": self.provenance_hash,
            "created_at": self.created_at.isoformat(),
        }

    def anonymised_preview(self) -> Dict[str, Any]:
        """Safe summary for internal dashboard 'latest ingestion' list."""
        return {
            "id": self.id,
            "data_type": self.data_type,
            "industry": self.industry,
            "location": self.location,
            "qa_score": self.qa_score,
            "metrics_summary": _metrics_summary(self.metrics, self.data_type),
            "created_at": self.created_at.isoformat(),
        }


def _metrics_summary(metrics: Dict[str, Any], data_type: str) -> str:
    if data_type == "cold_email":
        rr = metrics.get("reply_rate")
        return f"reply_rate={rr}" if rr is not None else "cold email signals"
    if data_type == "seo":
        return f"weeks_to_rank={metrics.get('weeks_to_first_change', '?')}"
    if data_type == "google_ads":
        return f"cpl_bucket={metrics.get('cpl_bucket', '?')}"
    if data_type == "lead_qualification":
        return f"fit={metrics.get('fit_score')} outcome={metrics.get('outcome')}"
    return "recorded"
