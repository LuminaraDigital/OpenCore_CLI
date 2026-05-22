"""Aggregate validator verdicts into consensus."""

from __future__ import annotations

from typing import List

from services.validation.credits_service import apply_consensus_credits
from services.validation.models import (
    ConsensusResult,
    Stance,
    ValidatorVerdict,
)


def _stance(v: ValidatorVerdict) -> Stance:
    action = (v.recommended_action or "").lower()
    if action in ("reject", "escalate"):
        return "reject"
    if action in ("review", "continue"):
        return "needs_review"
    if action == "approve" or (v.complete and v.quality_score >= 0.75):
        return "approve"
    if v.complete and v.quality_score >= 0.65:
        return "approve"
    if v.complete or v.quality_score >= 0.45:
        return "needs_review"
    return "reject"


class ConsensusCalculator:
    def calculate(
        self,
        verdicts: List[ValidatorVerdict],
        *,
        task_type: str = "content",
    ) -> ConsensusResult:
        stances = [_stance(v) for v in verdicts]
        n = len(stances) or 1
        approve = stances.count("approve")
        review = stances.count("needs_review")
        reject = stances.count("reject")

        if approve == n:
            consensus_score = 1.0
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict="approved",
                confidence=0.95,
                dissent_summary=None,
                luma_credits_awarded=0,
                approval_type=None,
                risk_level="LOW",
            )
        elif reject == n:
            consensus_score = 1.0
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict="rejected",
                confidence=0.95,
                dissent_summary=self.generate_dissent_summary(verdicts),
                luma_credits_awarded=0,
                approval_type="VALIDATION_REJECTED",
                risk_level="LOW",
            )
        elif approve >= 2 and review <= 1 and reject == 0:
            consensus_score = 0.67 if approve == 2 else 1.0
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict="approved",
                confidence=0.75 if approve == 2 else 0.95,
                dissent_summary=self.generate_dissent_summary(verdicts) if review else None,
                luma_credits_awarded=0,
                approval_type="VALIDATION_APPROVED",
                risk_level="LOW",
            )
        elif review >= 2:
            consensus_score = 0.67 if review == 2 else 1.0
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict="needs_review",
                confidence=0.70,
                dissent_summary=self.generate_dissent_summary(verdicts),
                luma_credits_awarded=0,
                approval_type="VALIDATION_REVIEW",
                risk_level="MEDIUM",
            )
        elif approve == 1 and reject >= 1:
            consensus_score = 0.0
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict="escalate",
                confidence=0.30,
                dissent_summary=self.generate_dissent_summary(verdicts),
                luma_credits_awarded=0,
                approval_type="HUMAN_ARBITRATION",
                risk_level="HIGH",
            )
        else:
            # Mixed without clear majority
            consensus_score = max(approve, review, reject) / float(n)
            if consensus_score < 0.34:
                final = "escalate"
                conf = 0.30
                risk = "HIGH"
                approval = "HUMAN_ARBITRATION"
            else:
                final = "needs_review"
                conf = 0.55
                risk = "MEDIUM"
                approval = "VALIDATION_REVIEW"
            result = ConsensusResult(
                consensus_score=consensus_score,
                final_verdict=final,  # type: ignore
                confidence=conf,
                dissent_summary=self.generate_dissent_summary(verdicts),
                luma_credits_awarded=0,
                approval_type=approval,
                risk_level=risk,
            )

        result.luma_credits_awarded = apply_consensus_credits(task_type, result)
        return result

    def generate_dissent_summary(self, verdicts: List[ValidatorVerdict]) -> str:
        if len(verdicts) < 2:
            return ""
        parts = []
        for v in verdicts:
            label = v.validator_role.replace("_", " ").title()
            parts.append(
                f"The {label} rated quality {v.quality_score:.0%} "
                f"({'complete' if v.complete else 'incomplete'}) — {v.reasoning[:200]}"
            )
        if len(parts) >= 2:
            return (
                parts[0]
                + " "
                + parts[1]
                + (" " + parts[2] if len(parts) > 2 else "")
                + " Human review recommended."
            )
        return " ".join(parts)
