"""Swarm domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from services.lead_gen.models import EmailDraft, LeadCandidate
from services.marketing_intelligence.models import WeeklyReport

WorkflowType = Literal[
    "concurrent",
    "mixture_of_agents",
    "sequential",
    "hierarchical",
    "router",
]


@dataclass
class SwarmResult:
    session_id: str
    workflow_type: WorkflowType
    output: Any
    agents_used: List[str] = field(default_factory=list)
    learnings_stored: int = 0
    raw: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EmailEnsembleResult:
    variants: List[EmailDraft]
    selected: EmailDraft
    aggregator_reasoning: str
    variant_labels: List[str] = field(default_factory=list)


@dataclass
class MarketingStrategy:
    objective: str
    markdown: str
    channel_plans: Dict[str, str] = field(default_factory=dict)
    raw: str = ""


@dataclass
class SwarmLearning:
    lesson: str
    context: str
    domain: str
    confidence: float
    profile_id: str
    created_at: str


@dataclass
class AgentActivity:
    id: str
    name: str
    status: Literal["idle", "thinking", "executing", "done"] = "idle"


@dataclass
class SwarmActivityState:
    active: bool = False
    workflow_type: Optional[WorkflowType] = None
    step: str = ""
    completed: int = 0
    total: int = 0
    agents: List[AgentActivity] = field(default_factory=list)
    learnings_count: int = 0
    eta_seconds: Optional[int] = None
