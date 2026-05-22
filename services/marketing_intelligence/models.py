"""Data models for the Marketing Intelligence Engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

ActionType = Literal["SEO", "ADS", "CONTENT", "LEAD_GEN", "ANALYTICS", "WEBSITE"]
EffortLevel = Literal["quick_win", "moderate", "project"]


@dataclass
class Anomaly:
    metric: str
    change_percent: float
    direction: Literal["up", "down"]
    likely_cause: str
    source: str = "engine"


@dataclass
class UnifiedFinding:
    """Normalised finding from any analyser module."""

    source: str
    category: str
    title: str
    summary: str
    detail: str
    impact_score: float
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TrafficFindings:
    summary: str
    anomalies: List[Anomaly] = field(default_factory=list)
    top_landing_pages: List[Dict[str, Any]] = field(default_factory=list)
    source_changes: List[Dict[str, Any]] = field(default_factory=list)
    conversion_rate_delta: Optional[float] = None


@dataclass
class AdsFindings:
    wasted_spend_aud: float
    top_wasted_keywords: List[Dict[str, Any]] = field(default_factory=list)
    low_qs_adgroups: List[Dict[str, Any]] = field(default_factory=list)
    copy_freshness_issues: List[str] = field(default_factory=list)
    recommended_pauses: List[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class SearchFindings:
    top_opportunity_queries: List[Dict[str, Any]] = field(default_factory=list)
    ctr_underperformers: List[Dict[str, Any]] = field(default_factory=list)
    position_drops: List[Dict[str, Any]] = field(default_factory=list)
    featured_snippet_opportunities: List[Dict[str, Any]] = field(default_factory=list)
    local_seo_gaps: List[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class WebsiteFindings:
    missing_meta_titles: List[Dict[str, str]] = field(default_factory=list)
    missing_schema: List[str] = field(default_factory=list)
    page_speed_estimate: str = ""
    mobile_issues_detected: List[str] = field(default_factory=list)
    content_gaps: List[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class EmailFindings:
    open_rate_delta: Optional[float] = None
    click_rate_delta: Optional[float] = None
    top_subject_lines: List[str] = field(default_factory=list)
    underperforming_campaigns: List[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class ActionItem:
    id: str
    type: ActionType
    title: str
    description: str
    estimated_impact: str
    effort: EffortLevel
    draft_available: bool
    requires_approval: bool
    priority_score: float
    draft_content: Optional[str] = None


@dataclass
class DraftAsset:
    action_id: str
    asset_type: str
    title: str
    content: str


@dataclass
class WeeklyReport:
    profile_id: str
    week_ending: date
    markdown: str
    findings: List[UnifiedFinding]
    actions: List[ActionItem]
    anomalies: List[Anomaly]
    drafts: List[DraftAsset]
    report_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
