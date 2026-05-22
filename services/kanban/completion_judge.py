"""Completion Judge — routes finished marketing work to the approval inbox."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Literal, Optional

from services.lead_gen.brain_client import LuminaraBrainClient

logger = logging.getLogger(__name__)

Routing = Literal["approval_inbox", "human_review", "auto_continue", "blocked"]
Recommended = Literal["approve", "review", "continue", "escalate"]


@dataclass
class JudgeVerdict:
    complete: bool
    confidence: float
    reason: str
    recommended_action: Recommended
    routing: Routing


JUDGE_SYSTEM = """You are the Luminara Completion Judge for marketing kanban tasks.
Evaluate whether the agent output satisfies the task. Marketing deliverables require human sign-off before going live.

Respond with JSON only:
{
  "complete": true|false,
  "confidence": 0.0-1.0,
  "reason": "one paragraph",
  "recommended_action": "approve|review|continue|escalate",
  "routing": "approval_inbox|human_review|auto_continue|blocked"
}

Rules:
- Never route client-facing emails or ads changes to auto_continue.
- If output is thin or missing specifics, recommended_action=continue.
- If ready for Kim/Babatundji review, routing=approval_inbox.
"""


class CompletionJudge:
    def evaluate(
        self,
        task_id: str,
        agent_output: str,
        task_body: str,
        *,
        mock: bool = False,
    ) -> JudgeVerdict:
        if mock or not agent_output.strip():
            return self._heuristic(task_id, agent_output, task_body)

        prompt = (
            f"Task ID: {task_id}\n\n"
            f"Task specification:\n{task_body[:4000]}\n\n"
            f"Agent output:\n{agent_output[:8000]}"
        )
        try:
            client = LuminaraBrainClient(model="luminara-brain-fast")
            raw = client.complete_json(
                prompt,
                system=JUDGE_SYSTEM,
                temperature=0.2,
            )
            return self._from_dict(raw)
        except Exception as exc:
            logger.warning("Judge LLM failed, using heuristic: %s", exc)
            return self._heuristic(task_id, agent_output, task_body)

    def _from_dict(self, data: dict) -> JudgeVerdict:
        return JudgeVerdict(
            complete=bool(data.get("complete", False)),
            confidence=float(data.get("confidence", 0.5)),
            reason=str(data.get("reason", "")),
            recommended_action=data.get("recommended_action", "review"),  # type: ignore
            routing=data.get("routing", "approval_inbox"),  # type: ignore
        )

    def _heuristic(self, task_id: str, output: str, body: str) -> JudgeVerdict:
        has_react = "Think:" in output and "Act:" in output
        has_specific = bool(re.search(r"\d+", output))
        complete = has_react and len(output) > 120
        if complete and has_specific:
            return JudgeVerdict(
                complete=True,
                confidence=0.72,
                reason="Output shows ReAct structure and concrete details; send to approval inbox.",
                recommended_action="review",
                routing="approval_inbox",
            )
        return JudgeVerdict(
            complete=False,
            confidence=0.4,
            reason="Output needs more work before human review.",
            recommended_action="continue",
            routing="auto_continue",
        )

    def should_escalate(self, task_id: str, board: Optional[str] = None) -> bool:
        """True if task missed 3+ heartbeats or exceeded 2× expected runtime."""
        from services.kanban.kanban_db import KanbanDB
        from services.kanban.task_duration import (
            HEARTBEAT_INTERVAL_SECONDS,
            expected_duration_seconds,
        )

        db = KanbanDB(board)
        task = db.get_task(task_id)
        if not task or task.get("status") != "running":
            return False

        now = int(__import__("time").time())
        last_hb = task.get("last_heartbeat_at") or task.get("started_at") or task.get("created_at")
        if last_hb:
            missed = (now - int(last_hb)) // HEARTBEAT_INTERVAL_SECONDS
            if missed >= 3:
                return True

        started = task.get("started_at") or task.get("created_at")
        if started:
            elapsed = now - int(started)
            budget = expected_duration_seconds(
                task.get("title") or "",
                task.get("body"),
                task_type=task.get("task_type"),
            )
            if elapsed > 2 * budget:
                return True
        return False

