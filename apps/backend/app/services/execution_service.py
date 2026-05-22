"""Claw Code execution orchestration for the Luminara control plane."""

from __future__ import annotations

import asyncio
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from services.audit_log import log_action
from services.lead_gen.parallel_icp_researcher import ParallelICPResearcher
from services.runtimes.claw_job_store import ClawJob, create_job, get_job, save_job
from services.runtimes.claw_runtime import ClawRuntime
from services.runtimes.claw_skill_adapter import port_bundled_luminara_skills

logger = logging.getLogger(__name__)

_runtime: Optional[ClawRuntime] = None
_metrics_lock = threading.Lock()
_last_batch: Dict[str, Any] = {}


def get_runtime() -> ClawRuntime:
    global _runtime
    if _runtime is None:
        _runtime = ClawRuntime()
    return _runtime


def get_claw_status() -> Dict[str, Any]:
    rt = get_runtime()
    health = rt.health_check()
    sessions = rt.list_sessions(limit=10)
    with _metrics_lock:
        last = dict(_last_batch)
    return {
        "present": health.present,
        "binary_path": health.binary_path,
        "doctor_ok": health.doctor_ok,
        "doctor": health.doctor_raw,
        "ollama_configured": health.ollama_configured,
        "message": health.message,
        "active_sessions": len(sessions),
        "sessions": sessions,
        "last_batch": last,
        "config_path": str(rt.config_path),
    }


def _run_async(coro):
    return asyncio.run(coro)


def _record_batch(meta: Dict[str, Any], elapsed: float, count: int) -> None:
    global _last_batch
    with _metrics_lock:
        _last_batch = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "business_count": count,
            "elapsed_seconds": round(elapsed, 3),
            "seconds_per_business": round(elapsed / max(count, 1), 3),
            **meta,
        }


def start_prompt_job(prompt: str, model: str, profile_id: Optional[str]) -> ClawJob:
    job = create_job("prompt", profile_id=profile_id, prompt=prompt, model=model)

    def _worker() -> None:
        job.status = "running"
        save_job(job)
        try:
            rt = get_runtime()
            port_bundled_luminara_skills()
            text = rt.run_prompt(prompt, model=model)
            job.result = {"response": text}
            job.status = "completed"
            log_action(
                "CLAW_PROMPT",
                "execution_service",
                f"prompt completed ({len(text)} chars)",
            )
        except Exception as exc:
            job.status = "failed"
            job.error = str(exc)
            log_action(
                "CLAW_ERROR",
                "execution_service",
                str(exc),
                outcome="error",
            )
        save_job(job)

    threading.Thread(target=_worker, daemon=True).start()
    return job


def start_batch_job(
    prompts: List[str],
    model: str,
    profile_id: Optional[str],
    kind: str = "batch",
) -> ClawJob:
    job = create_job(kind, profile_id=profile_id, count=len(prompts), model=model)

    async def _run() -> None:
        import time

        t0 = time.perf_counter()
        rt = get_runtime()
        port_bundled_luminara_skills()
        responses = await rt.run_parallel(prompts, model=model)
        elapsed = time.perf_counter() - t0
        job.result = {"responses": responses}
        job.status = "completed"
        _record_batch({"kind": kind, "job_id": job.job_id}, elapsed, len(prompts))
        log_action(
            "CLAW_BATCH",
            "execution_service",
            f"{len(prompts)} prompts in {elapsed:.1f}s",
        )

    def _worker() -> None:
        job.status = "running"
        save_job(job)
        try:
            _run_async(_run())
        except Exception as exc:
            job.status = "failed"
            job.error = str(exc)
            log_action("CLAW_ERROR", "execution_service", str(exc), outcome="error")
        save_job(job)

    threading.Thread(target=_worker, daemon=True).start()
    return job


def start_icp_batch_job(
    profile_id: str,
    businesses: List[str],
    batch_size: int = 10,
) -> ClawJob:
    job = create_job(
        "icp_batch",
        profile_id=profile_id,
        businesses=businesses,
        batch_size=batch_size,
    )

    def _worker() -> None:
        import time

        job.status = "running"
        save_job(job)
        try:
            t0 = time.perf_counter()
            researcher = ParallelICPResearcher(runtime=get_runtime())
            leads = researcher.research_batch(profile_id, businesses, batch_size)
            elapsed = time.perf_counter() - t0
            job.result = {
                "leads": [
                    {
                        "business_name": l.business_name,
                        "website": l.website,
                        "fit_score": l.fit_score,
                        "fit_reasoning": l.fit_reasoning,
                        "industry": l.industry,
                        "location": l.location,
                    }
                    for l in leads
                ]
            }
            job.status = "completed"
            _record_batch({"kind": "icp_batch"}, elapsed, len(businesses))
            log_action(
                "CLAW_ICP_BATCH",
                "execution_service",
                f"{len(leads)} leads from {len(businesses)} businesses",
            )
        except Exception as exc:
            job.status = "failed"
            job.error = str(exc)
            log_action("CLAW_ERROR", "execution_service", str(exc), outcome="error")
        save_job(job)

    threading.Thread(target=_worker, daemon=True).start()
    return job


def start_sandbox_job(
    prompt: str,
    workspace_dir: str,
    profile_id: Optional[str],
) -> ClawJob:
    job = create_job(
        "sandbox",
        profile_id=profile_id,
        workspace=workspace_dir,
        prompt=prompt,
    )

    def _worker() -> None:
        job.status = "running"
        save_job(job)
        try:
            result = get_runtime().run_sandboxed(prompt, workspace_dir)
            job.result = {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.exit_code,
                "files_modified": result.files_modified,
            }
            job.status = "completed" if result.exit_code == 0 else "failed"
            if result.exit_code != 0:
                job.error = result.stderr or "sandbox non-zero exit"
            log_action(
                "CLAW_SANDBOX",
                "execution_service",
                f"exit={result.exit_code} files={len(result.files_modified)}",
                outcome="ok" if result.exit_code == 0 else "error",
            )
        except Exception as exc:
            job.status = "failed"
            job.error = str(exc)
            log_action("CLAW_ERROR", "execution_service", str(exc), outcome="error")
        save_job(job)

    threading.Thread(target=_worker, daemon=True).start()
    return job


def serialize_job(job: ClawJob) -> Dict[str, Any]:
    return {
        "job_id": job.job_id,
        "kind": job.kind,
        "status": job.status,
        "created_at": job.created_at,
        "profile_id": job.profile_id,
        "error": job.error,
        "result": job.result,
        "meta": job.meta,
    }
