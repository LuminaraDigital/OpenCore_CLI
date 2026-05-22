"""Multi-party validation — three independent validators + consensus."""

from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Optional

from services.kanban.completion_judge import CompletionJudge
from services.lead_gen.brain_client import LuminaraBrainClient
from services.validation.consensus_calculator import ConsensusCalculator
from services.validation.models import ValidationConsensus, ValidatorVerdict
from services.validation.validator_registry import PEER_A_SYSTEM, get_registry
from services.validation.validation_store import append_history, save_consensus

logger = logging.getLogger(__name__)

MOCK_MODE = os.environ.get("LUMINARA_VALIDATION_MOCK", "0").lower() in ("1", "true", "yes")


def _infer_task_type(task_body: str, explicit: Optional[str] = None) -> str:
    if explicit:
        return explicit
    text = (task_body or "").lower()
    if "cold email" in text or "outreach" in text:
        return "cold_email"
    if "seo" in text or "search console" in text:
        return "seo_audit"
    if "ads" in text or "google ads" in text:
        return "ads_audit"
    if "weekly" in text or "intelligence" in text:
        return "weekly_report"
    if "lead" in text and "score" in text:
        return "lead_scoring"
    if "icp" in text or "lead research" in text:
        return "lead_gen"
    return "content"


def _judge_to_validator(judge, role: str = "primary") -> ValidatorVerdict:
    qs = judge.confidence if judge.complete else max(0.0, judge.confidence - 0.2)
    return ValidatorVerdict(
        validator_role=role,
        complete=judge.complete,
        quality_score=min(1.0, max(0.0, qs)),
        reasoning=judge.reason,
        recommended_action=judge.recommended_action,
        model_used="luminara-brain-fast",
    )


def _dict_to_validator(data: dict, role: str, model: str) -> ValidatorVerdict:
    return ValidatorVerdict(
        validator_role=role,
        complete=bool(data.get("complete", False)),
        quality_score=float(data.get("quality_score", 0.5)),
        reasoning=str(data.get("reasoning", "")),
        recommended_action=str(data.get("recommended_action", "review")),
        model_used=model,
    )


def _mock_peer_a(agent_output: str, task_body: str) -> ValidatorVerdict:
    generic = "your business" in agent_output.lower() and len(agent_output) < 200
    return ValidatorVerdict(
        validator_role="peer_a_client",
        complete=not generic and len(agent_output) > 100,
        quality_score=0.55 if generic else 0.82,
        reasoning=(
            "Output feels too generic for a real client engagement."
            if generic
            else "Readable and specific enough that a business owner would consider using it."
        ),
        recommended_action="review" if generic else "approve",
        model_used="mock",
    )


def _mock_peer_b(agent_output: str, task_body: str, task_type: str) -> ValidatorVerdict:
    has_cta = bool(re.search(r"(call|book|reply|schedule|click)", agent_output, re.I))
    has_specific = bool(re.search(r"\d+|%|Melbourne|Allied", agent_output, re.I))
    score = 0.88 if has_cta and has_specific else 0.62
    return ValidatorVerdict(
        validator_role="peer_b_specialist",
        complete=has_cta and len(agent_output) > 80,
        quality_score=score,
        reasoning=(
            "Strong specialist structure with CTA and concrete details."
            if score >= 0.8
            else "Technically acceptable but CTA or specificity could be stronger."
        ),
        recommended_action="approve" if score >= 0.8 else "review",
        model_used="mock",
    )


class MultiPartyValidator:
    def __init__(self) -> None:
        self._primary = CompletionJudge()
        self._calculator = ConsensusCalculator()
        self._registry = get_registry()

    async def validate(
        self,
        task_id: str,
        agent_output: str,
        task_body: str,
        task_type: str,
        *,
        assignee: Optional[str] = None,
        mock: Optional[bool] = None,
    ) -> ValidationConsensus:
        use_mock = MOCK_MODE if mock is None else mock
        tt = _infer_task_type(task_body, task_type)
        prompt = (
            f"Task ID: {task_id}\n\nTask:\n{task_body[:3000]}\n\nOutput:\n{agent_output[:8000]}"
        )

        if use_mock:
            primary_j = self._primary.evaluate(
                task_id, agent_output, task_body, mock=True
            )
            primary = _judge_to_validator(primary_j, "primary")
            peer_a = _mock_peer_a(agent_output, task_body)
            peer_b = _mock_peer_b(agent_output, task_body, tt)
        else:
            primary_j, peer_a, peer_b = await asyncio.gather(
                asyncio.to_thread(
                    self._primary.evaluate, task_id, agent_output, task_body
                ),
                asyncio.to_thread(self._run_peer_a, prompt),
                asyncio.to_thread(self._run_peer_b, prompt, tt),
            )
            primary = _judge_to_validator(primary_j, "primary")

        consensus_result = self._calculator.calculate(
            [primary, peer_a, peer_b], task_type=tt
        )

        out = ValidationConsensus(
            task_id=task_id,
            primary_verdict=primary,
            peer_a_verdict=peer_a,
            peer_b_verdict=peer_b,
            consensus_score=consensus_result.consensus_score,
            final_verdict=consensus_result.final_verdict,
            confidence=consensus_result.confidence,
            dissent_summary=consensus_result.dissent_summary,
            luma_credits_awarded=consensus_result.luma_credits_awarded,
            task_type=tt,
            assignee=assignee,
        )
        save_consensus(out)
        append_history(task_id, {"event": "validated", **out.to_dict()})
        self._log_kanban_event(task_id, out)
        return out

    def validate_sync(
        self,
        task_id: str,
        agent_output: str,
        task_body: str,
        task_type: str,
        *,
        assignee: Optional[str] = None,
        mock: Optional[bool] = None,
    ) -> ValidationConsensus:
        """Synchronous entry for kanban completion path."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    return pool.submit(
                        asyncio.run,
                        self.validate(
                            task_id,
                            agent_output,
                            task_body,
                            task_type,
                            assignee=assignee,
                            mock=mock,
                        ),
                    ).result()
        except RuntimeError:
            pass
        return asyncio.run(
            self.validate(
                task_id,
                agent_output,
                task_body,
                task_type,
                assignee=assignee,
                mock=mock,
            )
        )

    def _run_peer_a(self, prompt: str) -> ValidatorVerdict:
        try:
            raw = LuminaraBrainClient(model="luminara-brain-fast").complete_json(
                prompt, system=PEER_A_SYSTEM, temperature=0.3
            )
            return _dict_to_validator(raw, "peer_a_client", "luminara-brain-fast")
        except Exception as exc:
            logger.warning("Peer A failed: %s", exc)
            return ValidatorVerdict(
                validator_role="peer_a_client",
                complete=False,
                quality_score=0.5,
                reasoning=f"Validator unavailable: {exc}",
                recommended_action="review",
                model_used="fallback",
            )

    def _run_peer_b(self, prompt: str, task_type: str) -> ValidatorVerdict:
        system = self._registry.specialist_prompt(task_type)
        try:
            raw = LuminaraBrainClient(model="luminara-brain-fast").complete_json(
                prompt, system=system, temperature=0.25
            )
            return _dict_to_validator(raw, "peer_b_specialist", "luminara-brain-fast")
        except Exception as exc:
            logger.warning("Peer B failed: %s", exc)
            return ValidatorVerdict(
                validator_role="peer_b_specialist",
                complete=False,
                quality_score=0.5,
                reasoning=f"Validator unavailable: {exc}",
                recommended_action="review",
                model_used="fallback",
            )

    def _log_kanban_event(self, task_id: str, consensus: ValidationConsensus) -> None:
        try:
            from services.kanban.kanban_db import KanbanDB
            import json as _json

            db = KanbanDB()
            conn = db._write_conn()
            try:
                from hermes_cli import kanban_db as kb

                with kb.write_txn(conn):
                    conn.execute(
                        "INSERT INTO task_events (task_id, run_id, kind, payload, created_at) "
                        "VALUES (?, NULL, 'multi_party_validation', ?, strftime('%s','now'))",
                        (task_id, _json.dumps(consensus.to_dict())),
                    )
            finally:
                conn.close()
        except Exception as exc:
            logger.debug("Kanban validation event skipped: %s", exc)
