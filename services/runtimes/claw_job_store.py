"""Persistent async job state for Claw Code execution."""

from __future__ import annotations

import json
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from hermes_constants import get_hermes_home

_lock = threading.Lock()

JobKind = Literal["prompt", "batch", "sandbox", "icp_batch", "email_batch"]
JobStatus = Literal["pending", "running", "completed", "failed"]


@dataclass
class ClawJob:
    job_id: str
    kind: JobKind
    status: JobStatus
    created_at: str
    profile_id: Optional[str] = None
    error: Optional[str] = None
    result: Any = None
    meta: Dict[str, Any] = field(default_factory=dict)


def _jobs_dir() -> Path:
    path = get_hermes_home() / "execution" / "claw_jobs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _path(job_id: str) -> Path:
    return _jobs_dir() / f"{job_id}.json"


def create_job(kind: JobKind, profile_id: Optional[str] = None, **meta: Any) -> ClawJob:
    from datetime import datetime, timezone

    job = ClawJob(
        job_id=str(uuid.uuid4()),
        kind=kind,
        status="pending",
        created_at=datetime.now(timezone.utc).isoformat(),
        profile_id=profile_id,
        meta=meta,
    )
    save_job(job)
    return job


def save_job(job: ClawJob) -> None:
    payload = {
        "job_id": job.job_id,
        "kind": job.kind,
        "status": job.status,
        "created_at": job.created_at,
        "profile_id": job.profile_id,
        "error": job.error,
        "result": job.result,
        "meta": job.meta,
    }
    with _lock:
        _path(job.job_id).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def get_job(job_id: str) -> Optional[ClawJob]:
    p = _path(job_id)
    if not p.is_file():
        return None
    with _lock:
        data = json.loads(p.read_text(encoding="utf-8"))
    return ClawJob(
        job_id=data["job_id"],
        kind=data["kind"],
        status=data["status"],
        created_at=data["created_at"],
        profile_id=data.get("profile_id"),
        error=data.get("error"),
        result=data.get("result"),
        meta=data.get("meta", {}),
    )


def list_recent_jobs(limit: int = 20) -> List[ClawJob]:
    jobs: List[ClawJob] = []
    for p in sorted(_jobs_dir().glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[
        :limit
    ]:
        job = get_job(p.stem)
        if job:
            jobs.append(job)
    return jobs
