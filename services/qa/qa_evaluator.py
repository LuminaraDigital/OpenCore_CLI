"""Retroactive QA evaluation — hindsight quality vs original validation."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from services.lead_gen.brain_client import LuminaraBrainClient
from services.qa.models import DriftSignal, QAAction, QAVerdict
from services.qa.performance_tracker import PerformanceTracker
from services.validation.validation_store import load_consensus

logger = logging.getLogger(__name__)

MOCK_MODE = os.environ.get("LUMINARA_QA_MOCK", "0").lower() in ("1", "true", "yes")

QA_SYSTEM = """You are the Luminara QA auditor. Evaluate marketing deliverables in hindsight.
Was this output actually good — not just complete?

Respond JSON only:
{
  "qa_score": 0.0-1.0,
  "findings": ["bullet", "..."],
  "recommended_action": "no_action|update_soul|update_prompt|flag_for_review",
  "drift_signal": "improving|stable|declining|null"
}
"""


class QAEvaluator:
    def __init__(self) -> None:
        self._outcomes = PerformanceTracker()

    def evaluate_retroactively(
        self,
        task_id: str,
        original_output: str,
        task_type: str,
        outcome_data: Optional[dict] = None,
        *,
        employee_name: Optional[str] = None,
    ) -> QAVerdict:
        if outcome_data is None:
            rec = self._outcomes.get_outcome(task_id)
            outcome_data = rec.data if rec else None

        original = load_consensus(task_id) or {}
        orig_scores = self._original_scores(original)
        predicted = sum(orig_scores) / len(orig_scores) if orig_scores else 0.5

        if outcome_data:
            qa_score, findings, action, drift = self._score_from_outcome(
                outcome_data, task_type, original_output
            )
            outcome_informed = True
        elif MOCK_MODE:
            qa_score, findings, action, drift = self._mock_eval(
                original_output, predicted, task_type
            )
            outcome_informed = False
        else:
            qa_score, findings, action, drift = self._llm_eval(
                task_id, original_output, task_type, original
            )
            outcome_informed = False

        alignment = 1.0 - min(1.0, abs(qa_score - predicted))

        return QAVerdict(
            task_id=task_id,
            qa_score=round(qa_score, 3),
            original_validator_alignment=round(alignment, 3),
            outcome_informed=outcome_informed,
            drift_signal=drift,
            recommended_action=action,
            findings=findings,
            task_type=task_type,
            employee_name=employee_name,
        )

    def _original_scores(self, consensus: Dict[str, Any]) -> List[float]:
        scores = []
        for key in ("primary_verdict", "peer_a_verdict", "peer_b_verdict"):
            v = consensus.get(key) or {}
            if isinstance(v, dict) and "quality_score" in v:
                scores.append(float(v["quality_score"]))
        return scores

    def _score_from_outcome(
        self,
        outcome: dict,
        task_type: str,
        output: str,
    ) -> tuple[float, List[str], QAAction, Optional[DriftSignal]]:
        positive = bool(outcome.get("positive"))
        findings: List[str] = []

        if task_type in ("cold_email", "email_draft", "outreach", "lead_gen"):
            if outcome.get("replied") or outcome.get("meeting_booked"):
                qa_score = 0.9
                findings.append("Outcome positive: prospect engaged after send.")
                drift: Optional[DriftSignal] = "improving"
            else:
                qa_score = 0.35
                findings.append(
                    "False positive risk: output was approved but generated no reply."
                )
                drift = "declining"
        elif task_type in ("seo_audit", "seo"):
            traffic = float(outcome.get("traffic_change", 0))
            qa_score = 0.85 if traffic > 0 or positive else 0.4
            findings.append(
                f"SEO outcome: traffic change {traffic:+.1%}."
                if traffic
                else "No measurable SEO uplift yet."
            )
            drift = "stable"
        elif task_type in ("ads_audit", "ads_optim"):
            saved = float(outcome.get("waste_saved", 0))
            qa_score = 0.88 if saved > 0 or positive else 0.45
            findings.append(f"Ads outcome: waste saved ${saved:.0f}.")
            drift = "stable"
        else:
            sat = int(outcome.get("client_satisfaction", 3))
            qa_score = 0.5 + sat * 0.1
            findings.append(f"Client satisfaction {sat}/5.")
            drift = "stable"

        action: QAAction = "no_action"
        if qa_score < 0.45:
            action = "update_soul"
        elif qa_score < 0.55 and not positive:
            action = "flag_for_review"

        return qa_score, findings, action, drift

    def _mock_eval(
        self,
        output: str,
        predicted: float,
        task_type: str,
    ) -> tuple[float, List[str], QAAction, Optional[DriftSignal]]:
        has_specific = len(output) > 200 and any(c.isdigit() for c in output)
        qa_score = 0.82 if has_specific else 0.48
        gap = qa_score - predicted
        findings = []
        if gap < -0.25:
            findings.append(
                "Validators over-rated this output — QA hindsight score is materially lower."
            )
        elif gap > 0.25:
            findings.append("Validators under-rated — output performed better than predicted.")
        action: QAAction = "update_soul" if qa_score < 0.5 else "no_action"
        drift: Optional[DriftSignal] = "declining" if qa_score < 0.5 else "stable"
        return qa_score, findings, action, drift

    def _llm_eval(
        self,
        task_id: str,
        output: str,
        task_type: str,
        original: Dict[str, Any],
    ) -> tuple[float, List[str], QAAction, Optional[DriftSignal]]:
        learnings = self._arbitration_context()[:3000]
        prompt = (
            f"Task: {task_id} ({task_type})\n\n"
            f"Original validation:\n{json.dumps(original)[:4000]}\n\n"
            f"Output:\n{output[:6000]}\n\n"
            f"Past arbitration learnings:\n{learnings}"
        )
        try:
            raw = LuminaraBrainClient(model="luminara-brain-balanced").complete_json(
                prompt, system=QA_SYSTEM, temperature=0.15
            )
            qa_score = float(raw.get("qa_score", 0.5))
            findings = [str(x) for x in raw.get("findings", [])]
            action = raw.get("recommended_action", "no_action")
            drift_raw = raw.get("drift_signal")
            drift = drift_raw if drift_raw in ("improving", "stable", "declining") else None
            if action not in ("no_action", "update_soul", "update_prompt", "flag_for_review"):
                action = "no_action"
            return qa_score, findings, action, drift
        except Exception as exc:
            logger.warning("QA LLM failed: %s", exc)
            return self._mock_eval(output, 0.5, task_type)

    def _arbitration_context(self) -> str:
        from hermes_constants import get_hermes_home

        path = get_hermes_home() / "validation" / "arbitration_learnings.jsonl"
        if not path.is_file():
            return ""
        lines = path.read_text(encoding="utf-8").splitlines()[-10:]
        return "\n".join(lines)
