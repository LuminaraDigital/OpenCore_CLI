"""LUMA credits — awarded from multi-party validation consensus."""

from __future__ import annotations

from typing import Dict

from services.validation.models import ConsensusResult, FinalVerdict

# Base credits per task type (Phase 20 table)
BASE_CREDITS: Dict[str, int] = {
    "lead_gen": 80,
    "cold_email": 100,
    "seo_audit": 120,
    "ads_audit": 100,
    "weekly_report": 150,
    "report": 150,
    "content": 90,
    "lead_scoring": 60,
    "email_draft": 100,
    "outreach": 100,
    "default": 75,
}


def base_credits_for(task_type: str) -> int:
    return BASE_CREDITS.get(task_type, BASE_CREDITS["default"])


def award_credits(
    task_type: str,
    final_verdict: FinalVerdict,
    consensus_score: float,
    *,
    human_approved: bool = False,
    human_rejected: bool = False,
) -> int:
    """
    LUMA credit award rules from Phase 20 spec.
    """
    base = base_credits_for(task_type)

    if final_verdict == "rejected":
        return 0

    if final_verdict == "escalate":
        if human_approved:
            return int(base * 0.4)
        return 0

    if final_verdict == "needs_review":
        if human_approved:
            return int(base * 0.6)
        if human_rejected:
            return 0
        return 0

    if final_verdict == "approved":
        if consensus_score >= 0.99:
            return base
        if consensus_score >= 0.66:
            return int(base * 0.8)
        return int(base * 0.6)

    return 0


def apply_consensus_credits(task_type: str, consensus: ConsensusResult) -> int:
    return award_credits(
        task_type,
        consensus.final_verdict,
        consensus.consensus_score,
    )
