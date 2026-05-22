"""Backend orchestration for multi-party validation."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from services.validation.arbitration_service import (
    ArbitrationService,
    list_open_cases,
    _load_case,
)
from services.validation.multi_validator import MultiPartyValidator
from services.validation.validation_store import (
    get_history,
    load_consensus,
    stats as validation_stats,
)

logger = logging.getLogger(__name__)


class ValidationService:
    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db
        self._validator = MultiPartyValidator()
        self._arbitration = ArbitrationService()

    def run_validation_sync(
        self,
        task_id: str,
        *,
        agent_output: str = "",
        task_body: str = "",
        task_type: str = "content",
        board: Optional[str] = None,
        profile_id: str = "default",
        mock: Optional[bool] = None,
    ) -> Dict[str, Any]:
        import asyncio

        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(
                self.run_validation(
                    task_id,
                    agent_output=agent_output,
                    task_body=task_body,
                    task_type=task_type,
                    board=board,
                    profile_id=profile_id,
                    mock=mock,
                )
            )
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(
                asyncio.run,
                self.run_validation(
                    task_id,
                    agent_output=agent_output,
                    task_body=task_body,
                    task_type=task_type,
                    board=board,
                    profile_id=profile_id,
                    mock=mock,
                ),
            ).result()

    async def run_validation(
        self,
        task_id: str,
        *,
        agent_output: str = "",
        task_body: str = "",
        task_type: str = "content",
        board: Optional[str] = None,
        profile_id: str = "default",
        mock: Optional[bool] = None,
    ) -> Dict[str, Any]:
        from services.kanban.kanban_db import KanbanDB
        from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

        b = board or DEFAULT_BOARD_SLUG
        task = KanbanDB(b).get_task(task_id)
        if not task:
            return {"ok": False, "error": "task not found"}

        output = agent_output or task.get("result") or ""
        body = task_body or task.get("body") or task.get("title") or ""
        tt = task_type or task.get("task_type") or "content"

        consensus = await self._validator.validate(
            task_id,
            output,
            body,
            tt,
            assignee=task.get("assignee"),
            mock=mock,
        )

        approval_id = None
        case_id = None

        if consensus.final_verdict == "escalate" or consensus.consensus_score < 0.34:
            case = self._arbitration.create_arbitration_case(
                task_id,
                consensus,
                db_session=self.db,
                board=b,
                profile_id=profile_id,
                agent_output=output,
            )
            case_id = case.case_id
            approval_id = case.approval_id
        elif self.db is not None:
            approval_id = self._create_validation_approval(
                task,
                consensus,
                board=b,
                profile_id=profile_id,
                agent_output=output,
            )
            self._block_for_approval(task_id, consensus, board=b)

        self._record_provenance(task, consensus, profile_id, output)

        return {
            "ok": True,
            "consensus": consensus.to_dict(),
            "approval_id": approval_id,
            "case_id": case_id,
        }

    def _record_provenance(self, task, consensus, profile_id: str, output: str) -> None:
        try:
            from services.provenance.provenance_hooks import (
                hook_credit_awarded,
                hook_task_completed,
                hook_validation_verdict,
            )
            from services.provenance.models import LumaLedgerEntry

            hook_validation_verdict(consensus, profile_id=profile_id)
            hook_task_completed(
                task,
                output,
                profile_id=profile_id,
                validator_consensus=consensus.consensus_score,
                luma_credits=consensus.luma_credits_awarded,
            )
            if consensus.luma_credits_awarded > 0:
                hook_credit_awarded(
                    LumaLedgerEntry(
                        task_id=task["id"],
                        employee_name=task.get("assignee") or "unknown",
                        credits=consensus.luma_credits_awarded,
                        profile_id=profile_id,
                        task_type=consensus.task_type,
                    )
                )
        except Exception:
            pass

    def _create_validation_approval(
        self,
        task: dict,
        consensus,
        *,
        board: str,
        profile_id: str,
        agent_output: str,
    ) -> Optional[str]:
        from app.services.approval_service import ApprovalService

        atype = {
            "approved": "VALIDATION_APPROVED",
            "needs_review": "VALIDATION_REVIEW",
            "rejected": "VALIDATION_REJECTED",
        }.get(consensus.final_verdict, "KANBAN_TASK_COMPLETE")

        risk = "LOW" if consensus.final_verdict == "approved" else "MEDIUM"
        if consensus.final_verdict == "rejected":
            risk = "LOW"

        desc = (
            f"Multi-party validation: {consensus.final_verdict} "
            f"(consensus {consensus.consensus_score:.0%}, "
            f"+{consensus.luma_credits_awarded} LUMA). "
        )
        if consensus.dissent_summary:
            desc += consensus.dissent_summary

        row = ApprovalService(self.db).create_approval(
            atype,
            f"Validation: {task.get('title', task['id'])}",
            desc,
            {
                "task_id": task["id"],
                "board": board,
                "agent_output": agent_output,
                "consensus": consensus.to_dict(),
            },
            profile_id=profile_id,
            employee_name=consensus.assignee or task.get("assignee"),
            risk_level=risk,
        )
        return row.id

    def _block_for_approval(self, task_id: str, consensus, *, board: str) -> None:
        from services.kanban.kanban_cli import run_kanban
        from services.kanban.kanban_db import KanbanDB

        reason = f"Pending validation review ({consensus.final_verdict})"
        run_kanban("block", task_id, reason, board=board)
        KanbanDB(board).add_comment(
            task_id,
            "multi-party-validation",
            f"Consensus {consensus.consensus_score:.0%} — {consensus.final_verdict}. "
            f"LUMA preview: +{consensus.luma_credits_awarded}",
        )

    def get_consensus(self, task_id: str) -> Optional[Dict[str, Any]]:
        return load_consensus(task_id)

    def get_history(self, task_id: str) -> List[Dict[str, Any]]:
        return get_history(task_id)

    def list_arbitration(self) -> List[Dict[str, Any]]:
        return [c.to_dict() for c in list_open_cases()]

    def get_arbitration(self, case_id: str) -> Optional[Dict[str, Any]]:
        case = _load_case(case_id)
        return case.to_dict() if case else None

    def resolve_arbitration(
        self,
        case_id: str,
        human_verdict: str,
        arbitrator: str = "human",
        *,
        board: Optional[str] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        case = self._arbitration.resolve_arbitration(
            case_id,
            human_verdict,
            arbitrator,
            board=board,
            notes=notes,
        )
        return {"ok": True, "case": case.to_dict()}

    def stats(self) -> Dict[str, Any]:
        return validation_stats()
