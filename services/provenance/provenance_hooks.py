"""Event hooks — append provenance records on key Luminara lifecycle events."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from services.provenance.hash_chain import append_with_session
from services.provenance.hash_utils import sha256_text
from services.provenance.models import LumaLedgerEntry, ProvenanceRecord

logger = logging.getLogger(__name__)


def resolve_entity_id(
    task: Optional[Dict[str, Any]] = None,
    *,
    profile_id: Optional[str] = None,
    tenant: Optional[str] = None,
) -> str:
    if profile_id:
        return profile_id
    if task:
        if task.get("tenant"):
            return str(task["tenant"])
    if tenant:
        return tenant
    return "default"


def _safe_append(record_type: str, payload: dict, entity_id: str) -> Optional[ProvenanceRecord]:
    try:
        return append_with_session(record_type, payload, entity_id)
    except Exception as exc:
        logger.warning("Provenance append failed (%s): %s", record_type, exc)
        return None


def hook_task_created(task: Dict[str, Any], *, profile_id: Optional[str] = None) -> Optional[ProvenanceRecord]:
    entity = resolve_entity_id(task, profile_id=profile_id)
    payload = {
        "task_id": task.get("id") or task.get("task_id"),
        "task_type": task.get("task_type") or "content",
        "assignee": task.get("assignee"),
        "title_hash": sha256_text(task.get("title") or ""),
        "tenant_hash": sha256_text(str(task.get("tenant") or entity)),
    }
    return _safe_append("task_created", payload, entity)


def hook_task_completed(
    task: Dict[str, Any],
    output_summary: str,
    *,
    profile_id: Optional[str] = None,
    validator_consensus: Optional[float] = None,
    luma_credits: int = 0,
    completion_time_seconds: Optional[int] = None,
) -> Optional[ProvenanceRecord]:
    entity = resolve_entity_id(task, profile_id=profile_id)
    started = task.get("started_at") or task.get("created_at")
    completed = task.get("completed_at")
    if completion_time_seconds is None and started and completed:
        try:
            completion_time_seconds = int(completed) - int(started)
        except (TypeError, ValueError):
            completion_time_seconds = None

    payload = {
        "task_id": task.get("id") or task.get("task_id"),
        "task_type": task.get("task_type") or "content",
        "assignee": task.get("assignee"),
        "tenant_hash": sha256_text(str(task.get("tenant") or entity)),
        "output_hash": sha256_text(output_summary or task.get("result") or ""),
        "completion_time_seconds": completion_time_seconds,
        "validator_consensus": validator_consensus,
        "luma_credits": luma_credits,
    }
    return _safe_append("task_completed", payload, entity)


def hook_validation_verdict(consensus, *, profile_id: Optional[str] = None) -> Optional[ProvenanceRecord]:
    entity = profile_id or "default"
    if hasattr(consensus, "to_dict"):
        data = consensus.to_dict()
    else:
        data = dict(consensus)
    task_id = data.get("task_id", "")
    payload = {
        "task_id": task_id,
        "task_type": data.get("task_type"),
        "assignee": data.get("assignee"),
        "consensus_score": data.get("consensus_score"),
        "final_verdict": data.get("final_verdict"),
        "confidence": data.get("confidence"),
        "luma_credits_awarded": data.get("luma_credits_awarded", 0),
        "verdict_hash": sha256_text(
            str(data.get("primary_verdict", ""))
            + str(data.get("peer_a_verdict", ""))
            + str(data.get("peer_b_verdict", ""))
        ),
    }
    return _safe_append("validation_verdict", payload, entity)


def hook_approval_resolved(
    approval,
    verdict: str,
    editor: str,
    *,
    profile_id: Optional[str] = None,
) -> Optional[ProvenanceRecord]:
    import json

    entity = profile_id or getattr(approval, "profile_id", None) or "default"
    if hasattr(approval, "payload"):
        raw_payload = approval.payload
    elif isinstance(approval, dict):
        raw_payload = approval.get("payload", {})
    else:
        raw_payload = {}
    if isinstance(raw_payload, str):
        try:
            pl = json.loads(raw_payload)
        except json.JSONDecodeError:
            pl = {}
    else:
        pl = raw_payload or {}

    payload = {
        "approval_id": getattr(approval, "id", None) or approval.get("id"),
        "task_id": pl.get("task_id"),
        "approval_type": getattr(approval, "type", None) or approval.get("type"),
        "verdict": verdict,
        "editor": editor,
        "verdict_hash": sha256_text(f"{verdict}|{editor}"),
    }
    return _safe_append("approval_resolved", payload, entity)


def hook_credit_awarded(entry: LumaLedgerEntry) -> Optional[ProvenanceRecord]:
    payload = {
        "task_id": entry.task_id,
        "employee_name": entry.employee_name,
        "credits": entry.credits,
        "task_type": entry.task_type,
        "ledger_hash": sha256_text(f"{entry.task_id}|{entry.credits}|{entry.employee_name}"),
    }
    return _safe_append("credit_awarded", payload, entry.profile_id)


def hook_qa_finding(qa_verdict, *, profile_id: Optional[str] = None) -> Optional[ProvenanceRecord]:
    entity = profile_id or "default"
    if hasattr(qa_verdict, "to_dict"):
        data = qa_verdict.to_dict()
    else:
        data = dict(qa_verdict)
    payload = {
        "task_id": data.get("task_id"),
        "qa_score": data.get("qa_score"),
        "original_validator_alignment": data.get("original_validator_alignment"),
        "outcome_informed": data.get("outcome_informed"),
        "recommended_action": data.get("recommended_action"),
        "findings_hash": sha256_text("|".join(data.get("findings") or [])),
    }
    return _safe_append("qa_finding", payload, entity)
