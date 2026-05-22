"""Validation domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

FinalVerdict = Literal["approved", "needs_review", "rejected", "escalate"]
Stance = Literal["approve", "needs_review", "reject"]


@dataclass
class ValidatorVerdict:
    validator_role: str
    complete: bool
    quality_score: float
    reasoning: str
    recommended_action: str
    model_used: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "validator_role": self.validator_role,
            "complete": self.complete,
            "quality_score": self.quality_score,
            "reasoning": self.reasoning,
            "recommended_action": self.recommended_action,
            "model_used": self.model_used,
        }


@dataclass
class ValidationConsensus:
    task_id: str
    primary_verdict: ValidatorVerdict
    peer_a_verdict: ValidatorVerdict
    peer_b_verdict: ValidatorVerdict
    consensus_score: float
    final_verdict: FinalVerdict
    confidence: float
    dissent_summary: Optional[str] = None
    luma_credits_awarded: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    task_type: str = "content"
    assignee: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "assignee": self.assignee,
            "primary_verdict": self.primary_verdict.to_dict(),
            "peer_a_verdict": self.peer_a_verdict.to_dict(),
            "peer_b_verdict": self.peer_b_verdict.to_dict(),
            "consensus_score": self.consensus_score,
            "final_verdict": self.final_verdict,
            "confidence": self.confidence,
            "dissent_summary": self.dissent_summary,
            "luma_credits_awarded": self.luma_credits_awarded,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class ConsensusResult:
    consensus_score: float
    final_verdict: FinalVerdict
    confidence: float
    dissent_summary: Optional[str]
    luma_credits_awarded: int
    approval_type: Optional[str] = None
    risk_level: str = "MEDIUM"
