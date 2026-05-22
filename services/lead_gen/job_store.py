"""Persistent async job state for batch ICP research."""

from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Dict, Optional

from hermes_constants import get_hermes_home

from services.lead_gen.models import ResearchJob

_lock = threading.Lock()


def _jobs_dir() -> Path:
    path = get_hermes_home() / "lead_gen" / "jobs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _job_path(job_id: str) -> Path:
    return _jobs_dir() / f"{job_id}.json"


def create_research_job(profile_id: str, batch_size: int) -> ResearchJob:
    job = ResearchJob(
        job_id=str(uuid.uuid4()),
        profile_id=profile_id,
        status="pending",
        batch_size=batch_size,
        progress=0,
        total=batch_size,
    )
    save_job(job)
    return job


def save_job(job: ResearchJob) -> None:
    payload = {
        "job_id": job.job_id,
        "profile_id": job.profile_id,
        "status": job.status,
        "batch_size": job.batch_size,
        "progress": job.progress,
        "total": job.total,
        "error": job.error,
        "leads_created": job.leads_created,
        "result_ids": job.result_ids,
    }
    with _lock:
        _job_path(job.job_id).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def get_job(job_id: str) -> Optional[ResearchJob]:
    path = _job_path(job_id)
    if not path.is_file():
        return None
    with _lock:
        data = json.loads(path.read_text(encoding="utf-8"))
    return ResearchJob(
        job_id=data["job_id"],
        profile_id=data["profile_id"],
        status=data["status"],
        batch_size=data["batch_size"],
        progress=data["progress"],
        total=data["total"],
        error=data.get("error"),
        leads_created=data.get("leads_created", 0),
        result_ids=data.get("result_ids", []),
    )
