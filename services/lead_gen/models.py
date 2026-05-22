"""Lead generation domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Literal, Optional

MessageRole = Literal["lead", "rep", "system"]

Trajectory = Literal["warming", "stable", "cooling", "hot", "lost"]
Urgency = Literal["hot", "warm", "cold"]

PipelineStage = Literal[
    "RESEARCHED",
    "DRAFTED",
    "APPROVED",
    "SENT",
    "REPLIED",
    "SCORED",
    "MEETING_BOOKED",
    "CLOSED",
    "LOST",
]

STAGE_TO_DB_STATUS: Dict[str, str] = {
    "RESEARCHED": "researched",
    "DRAFTED": "drafted",
    "APPROVED": "approved",
    "SENT": "sent",
    "REPLIED": "replied",
    "SCORED": "scored",
    "MEETING_BOOKED": "meeting_booked",
    "CLOSED": "closed",
    "LOST": "lost",
}


@dataclass
class LeadCandidate:
    business_name: str
    website: str
    location: str
    industry: str
    fit_score: float
    fit_reasoning: str
    phone: Optional[str] = None
    google_maps_present: bool = False
    trigger_events: List[str] = field(default_factory=list)
    icp_match_factors: Dict[str, bool] = field(default_factory=dict)
    size_signals: str = ""
    lead_id: Optional[str] = None
    raw_signals: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PersonalisationResearch:
    page_titles: List[str] = field(default_factory=list)
    meta_descriptions: List[str] = field(default_factory=list)
    h1s: List[str] = field(default_factory=list)
    cta_texts: List[str] = field(default_factory=list)
    gmb_review_count: Optional[int] = None
    gmb_rating: Optional[float] = None
    gmb_last_post_days_ago: Optional[int] = None
    gmb_review_quotes: List[str] = field(default_factory=list)
    linkedin_snippets: List[str] = field(default_factory=list)
    news_mentions: List[str] = field(default_factory=list)
    running_google_ads: Optional[bool] = None
    striking_gap: str = ""
    crawl_errors: List[str] = field(default_factory=list)
    enrichment_sources: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_titles": self.page_titles,
            "meta_descriptions": self.meta_descriptions,
            "h1s": self.h1s,
            "cta_texts": self.cta_texts,
            "gmb_review_count": self.gmb_review_count,
            "gmb_rating": self.gmb_rating,
            "gmb_last_post_days_ago": self.gmb_last_post_days_ago,
            "gmb_review_quotes": self.gmb_review_quotes,
            "linkedin_snippets": self.linkedin_snippets,
            "news_mentions": self.news_mentions,
            "running_google_ads": self.running_google_ads,
            "striking_gap": self.striking_gap,
            "crawl_errors": self.crawl_errors,
            "enrichment_sources": self.enrichment_sources,
        }


@dataclass
class EmailDraft:
    subject_variants: List[str]
    opening_line: str
    problem_connection: str
    value_proposition: str
    social_proof: str
    cta: str
    body_markdown: str
    hook_observation: str
    ps_line: Optional[str] = None
    research: Optional[PersonalisationResearch] = None
    prompt_used: Optional[str] = None

    def to_markdown(self) -> str:
        subjects = "\n".join(f"{i}. {s}" for i, s in enumerate(self.subject_variants, 1))
        ps = f"\n\nP.S. {self.ps_line}" if self.ps_line else ""
        return (
            f"## Subject variants\n{subjects}\n\n"
            f"{self.body_markdown}{ps}"
        )


@dataclass
class Message:
    role: MessageRole
    content: str
    sent_at: Optional[str] = None


@dataclass
class ConversationScore:
    probability_score: int
    trajectory: Trajectory
    positive_signals: List[str]
    negative_signals: List[str]
    recommended_next_action: str
    urgency: Urgency
    suggested_response_draft: Optional[str] = None
    prompt_used: Optional[str] = None


@dataclass
class FollowUpEmail:
    sequence_index: int
    day_offset: int
    subject: str
    body: str
    angle: str
    prompt_used: Optional[str] = None


@dataclass
class ResearchJob:
    job_id: str
    profile_id: str
    status: Literal["pending", "running", "completed", "failed"]
    batch_size: int
    progress: int
    total: int
    error: Optional[str] = None
    leads_created: int = 0
    result_ids: List[str] = field(default_factory=list)
