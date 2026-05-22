"""Human arbitration for disputed multi-party validation (ZORO DAO equivalent)."""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.validation.credits_service import award_credits
from services.validation.models import ValidationConsensus

logger = logging.getLogger(__name__)

COLLECTION = "luminara_validation_arbitration"


@dataclass
class ArbitrationCase:
    case_id: str
    task_id: str
    validation_consensus: ValidationConsensus
    arbitration_verdict: Optional[str] = None
    arbitrator: Optional[str] = None
    resolved_at: Optional[datetime] = None
    luma_impact: int = 0
    approval_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "task_id": self.task_id,
            "validation_consensus": self.validation_consensus.to_dict(),
            "arbitration_verdict": self.arbitration_verdict,
            "arbitrator": self.arbitrator,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "luma_impact": self.luma_impact,
            "approval_id": self.approval_id,
        }


def _cases_dir() -> Path:
    p = get_hermes_home() / "validation" / "arbitration"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _save_case(case: ArbitrationCase) -> None:
    f = _cases_dir() / f"{case.case_id}.json"
    f.write_text(json.dumps(case.to_dict(), indent=2), encoding="utf-8")


def _load_case(case_id: str) -> Optional[ArbitrationCase]:
    f = _cases_dir() / f"{case_id}.json"
    if not f.is_file():
        return None
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    from services.validation.models import ValidatorVerdict

    vc = data.get("validation_consensus") or {}
    consensus = ValidationConsensus(
        task_id=vc.get("task_id", data.get("task_id", "")),
        primary_verdict=ValidatorVerdict(**vc["primary_verdict"]),
        peer_a_verdict=ValidatorVerdict(**vc["peer_a_verdict"]),
        peer_b_verdict=ValidatorVerdict(**vc["peer_b_verdict"]),
        consensus_score=float(vc.get("consensus_score", 0)),
        final_verdict=vc.get("final_verdict", "escalate"),
        confidence=float(vc.get("confidence", 0)),
        dissent_summary=vc.get("dissent_summary"),
        luma_credits_awarded=int(vc.get("luma_credits_awarded", 0)),
        task_type=vc.get("task_type", "content"),
        assignee=vc.get("assignee"),
    )
    resolved = data.get("resolved_at")
    return ArbitrationCase(
        case_id=data["case_id"],
        task_id=data["task_id"],
        validation_consensus=consensus,
        arbitration_verdict=data.get("arbitration_verdict"),
        arbitrator=data.get("arbitrator"),
        resolved_at=datetime.fromisoformat(resolved) if resolved else None,
        luma_impact=int(data.get("luma_impact", 0)),
        approval_id=data.get("approval_id"),
    )


def list_open_cases() -> List[ArbitrationCase]:
    out = []
    for f in _cases_dir().glob("*.json"):
        case = _load_case(f.stem)
        if case and case.arbitration_verdict is None:
            out.append(case)
    return out


def _embed(text: str) -> List[float]:
    import hashlib

    dim = 384
    vec = [0.0] * dim
    for i, ch in enumerate(hashlib.sha384(text.encode()).digest()):
        vec[i % dim] += (ch - 128) / 128.0
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]


def _store_learning(case: ArbitrationCase, human_verdict: str, reasoning: str = "") -> None:
    """Persist arbitration outcome for future validator / RL improvement."""
    payload = {
        "task_type": case.validation_consensus.task_type,
        "original_output": "",
        "validator_verdicts": [
            case.validation_consensus.primary_verdict.to_dict(),
            case.validation_consensus.peer_a_verdict.to_dict(),
            case.validation_consensus.peer_b_verdict.to_dict(),
        ],
        "human_verdict": human_verdict,
        "reasoning": reasoning or case.validation_consensus.dissent_summary or "",
    }
    local = get_hermes_home() / "validation" / "arbitration_learnings.jsonl"
    local.parent.mkdir(parents=True, exist_ok=True)
    with local.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload) + "\n")

    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, PointStruct, VectorParams

        from services.qdrant_env import qdrant_connection_kwargs

        client = QdrantClient(**qdrant_connection_kwargs(timeout=5))
        if not client.collection_exists(COLLECTION):
            client.create_collection(
                collection_name=COLLECTION,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
        text = json.dumps(payload)
        client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector=_embed(text),
                    payload=payload,
                )
            ],
        )
    except Exception as exc:
        logger.debug("Qdrant arbitration learning skipped: %s", exc)


class ArbitrationService:
    def create_arbitration_case(
        self,
        task_id: str,
        validation_consensus: ValidationConsensus,
        *,
        db_session=None,
        board: Optional[str] = None,
        profile_id: str = "default",
        agent_output: str = "",
    ) -> ArbitrationCase:
        case_id = str(uuid.uuid4())
        case = ArbitrationCase(
            case_id=case_id,
            task_id=task_id,
            validation_consensus=validation_consensus,
        )

        approval_id = None
        if db_session is not None:
            from app.services.approval_service import ApprovalService

            task_title = task_id
            try:
                from services.kanban.kanban_db import KanbanDB
                from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

                task = KanbanDB(board or DEFAULT_BOARD_SLUG).get_task(task_id)
                if task:
                    task_title = task.get("title") or task_id
            except Exception:
                pass

            svc = ApprovalService(db_session)
            row = svc.create_approval(
                "HUMAN_ARBITRATION",
                f"Arbitration: {task_title}",
                validation_consensus.dissent_summary
                or "Validators strongly disagree — human decision required.",
                {
                    "task_id": task_id,
                    "board": board,
                    "case_id": case_id,
                    "consensus": validation_consensus.to_dict(),
                    "agent_output": agent_output,
                    "validator_verdicts": [
                        validation_consensus.primary_verdict.to_dict(),
                        validation_consensus.peer_a_verdict.to_dict(),
                        validation_consensus.peer_b_verdict.to_dict(),
                    ],
                },
                profile_id=profile_id,
                employee_name=validation_consensus.assignee,
                risk_level="HIGH",
            )
            approval_id = row.id
            case.approval_id = approval_id

        from services.kanban.kanban_cli import run_kanban
        from services.kanban.kanban_db import KanbanDB
        from services.kanban.luminara_config import DEFAULT_BOARD_SLUG

        b = board or DEFAULT_BOARD_SLUG
        run_kanban("block", task_id, "DISPUTED: arbitration required — validators disagree", board=b)
        KanbanDB(b).add_comment(
            task_id,
            "validation",
            validation_consensus.dissent_summary or "Escalated to human arbitration.",
        )

        _save_case(case)
        return case

    def resolve_arbitration(
        self,
        case_id: str,
        human_verdict: str,
        arbitrator: str,
        *,
        board: Optional[str] = None,
        notes: str = "",
    ) -> ArbitrationCase:
        case = _load_case(case_id)
        if not case:
            raise ValueError(f"Arbitration case not found: {case_id}")

        verdict = human_verdict.lower().strip()
        vc = case.validation_consensus
        if verdict in ("approve", "approved", "override_approve"):
            credits = award_credits(
                vc.task_type,
                "escalate",
                vc.consensus_score,
                human_approved=True,
            )
            final = "approved"
        elif verdict in ("reject", "rejected"):
            credits = 0
            final = "rejected"
        else:
            credits = award_credits(
                vc.task_type,
                "needs_review",
                vc.consensus_score,
                human_approved=verdict in ("edit", "request_edit"),
                human_rejected=verdict == "reject",
            )
            final = "needs_review"

        case.arbitration_verdict = final
        case.arbitrator = arbitrator
        case.resolved_at = datetime.now(timezone.utc)
        case.luma_impact = credits
        _save_case(case)
        _store_learning(case, final, notes)

        try:
            from app.services import kanban_service as ksvc

            if final == "approved":
                ksvc.add_comment(
                    case.task_id,
                    arbitrator,
                    f"Arbitration resolved: approved. +{credits} LUMA. {notes}".strip(),
                    board=board,
                )
            elif final == "rejected":
                ksvc.block_task(case.task_id, "Rejected after arbitration", board=board)
            else:
                ksvc.add_comment(
                    case.task_id,
                    arbitrator,
                    f"Arbitration: edits requested. {notes}".strip(),
                    board=board,
                )
        except ImportError:
            pass

        return case
