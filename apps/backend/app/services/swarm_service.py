"""Marketing swarm orchestration for the Luminara backend."""

from __future__ import annotations

import logging
import threading
import uuid
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from services.audit_log import log_action
from services.swarms import soul_manager
from services.swarms.compounding_memory import list_recent_learnings
from services.swarms.luminara_swarm_config import apply_swarm_env, use_mock_swarm
from services.swarms.marketing_workflows import (
    generate_best_email_draft,
    run_lead_pipeline,
    run_strategy_swarm,
    run_weekly_intelligence_swarm,
)
from services.swarms import swarm_state
from services.swarms.swarm_router import route_task

logger = logging.getLogger(__name__)

_jobs: Dict[str, Dict[str, Any]] = {}
_jobs_lock = threading.Lock()


def _serialize(obj: Any) -> Any:
    if is_dataclass(obj):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [_serialize(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    return obj


def _finish_job(job_id: str, result: Any, *, error: Optional[str] = None) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        if not job:
            return
        job["status"] = "failed" if error else "completed"
        job["finished_at"] = datetime.now(timezone.utc).isoformat()
        job["result"] = _serialize(result) if not error else None
        job["error"] = error


def _start_job(kind: str, profile_id: str, worker) -> str:
    job_id = str(uuid.uuid4())
    with _jobs_lock:
        _jobs[job_id] = {
            "job_id": job_id,
            "kind": kind,
            "profile_id": profile_id,
            "status": "running",
            "started_at": datetime.now(timezone.utc).isoformat(),
        }

    def _run() -> None:
        try:
            apply_swarm_env()
            soul_manager.ensure_agent_identities()
            result = worker()
            _finish_job(job_id, result)
            log_action(
                f"SWARM_{kind.upper()}",
                "swarm_service",
                kind,
                profile_id=profile_id,
            )
        except Exception as exc:
            logger.exception("Swarm job %s failed", job_id)
            _finish_job(job_id, None, error=str(exc))

    threading.Thread(target=_run, daemon=True).start()
    return job_id


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    with _jobs_lock:
        job = _jobs.get(job_id)
        return dict(job) if job else None


def get_status() -> Dict[str, Any]:
    activity = swarm_state.get_activity()
    return {
        "mock_mode": use_mock_swarm(),
        "active": activity.active,
        "workflow_type": activity.workflow_type,
        "step": activity.step,
        "completed": activity.completed,
        "total": activity.total,
        "eta_seconds": activity.eta_seconds,
        "learnings_count": activity.learnings_count,
        "agents": [
            {"id": a.id, "name": a.name, "status": a.status}
            for a in activity.agents
        ],
    }


def start_weekly_intel(profile_id: str, connector_data: dict) -> str:
    return _start_job(
        "weekly_intel",
        profile_id,
        lambda: run_weekly_intelligence_swarm(profile_id, connector_data),
    )


def start_draft_email(profile_id: str, lead: Any, business_dna: Any) -> str:
    return _start_job(
        "draft_email",
        profile_id,
        lambda: generate_best_email_draft(lead, business_dna, profile_id),
    )


def start_lead_pipeline(
    profile_id: str, businesses: List[str], business_dna: Any
) -> str:
    return _start_job(
        "lead_pipeline",
        profile_id,
        lambda: run_lead_pipeline(businesses, business_dna, profile_id),
    )


def start_strategy(profile_id: str, objective: str, business_dna: Any) -> str:
    return _start_job(
        "strategy",
        profile_id,
        lambda: run_strategy_swarm(objective, business_dna, profile_id),
    )


def start_route(
    profile_id: str,
    task: str,
    business_dna: Any,
    *,
    connector_data: Optional[dict] = None,
    businesses: Optional[List[str]] = None,
) -> str:
    return _start_job(
        "route",
        profile_id,
        lambda: route_task(
            task,
            business_dna,
            profile_id=profile_id,
            connector_data=connector_data,
            businesses=businesses,
        ),
    )


def run_draft_email_sync(lead: Any, business_dna: Any, profile_id: str) -> Any:
    apply_swarm_env()
    soul_manager.ensure_agent_identities()
    return generate_best_email_draft(lead, business_dna, profile_id)


def get_learnings(profile_id: str, limit: int = 20) -> List[Dict[str, Any]]:
    return list_recent_learnings(profile_id, limit=limit)


def list_sessions(limit: int = 20) -> List[Dict[str, Any]]:
    return swarm_state.list_sessions(limit)
