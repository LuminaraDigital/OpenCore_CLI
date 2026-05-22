"""Claw Code execution API."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import execution_service as svc
from services.runtimes.claw_job_store import get_job
from services.runtimes.claw_runtime import ClawRuntime

router = APIRouter(prefix="/execution/claw", tags=["execution"])


class PromptRequest(BaseModel):
    prompt: str
    model: str = "luminara-brain-fast"
    profile_id: Optional[str] = None


class BatchRequest(BaseModel):
    prompts: List[str]
    model: str = "luminara-brain-fast"
    profile_id: Optional[str] = None
    max_workers: int = 4


class IcpBatchRequest(BaseModel):
    profile_id: str
    businesses: List[str] = Field(..., min_length=1)
    batch_size: int = 10


class SandboxRequest(BaseModel):
    prompt: str
    workspace_dir: str
    profile_id: Optional[str] = None


@router.get("/status")
async def claw_status():
    return svc.get_claw_status()


@router.post("/prompt")
async def claw_prompt(body: PromptRequest):
    job = svc.start_prompt_job(body.prompt, body.model, body.profile_id)
    return {"job_id": job.job_id, "status": job.status}


@router.post("/batch")
async def claw_batch(body: BatchRequest):
    job = svc.start_batch_job(body.prompts, body.model, body.profile_id)
    return {"job_id": job.job_id, "status": job.status}


@router.post("/icp-batch")
async def claw_icp_batch(body: IcpBatchRequest):
    job = svc.start_icp_batch_job(
        body.profile_id, body.businesses, body.batch_size
    )
    return {"job_id": job.job_id, "status": job.status}


@router.post("/sandbox")
async def claw_sandbox(body: SandboxRequest):
    job = svc.start_sandbox_job(body.prompt, body.workspace_dir, body.profile_id)
    return {"job_id": job.job_id, "status": job.status}


@router.get("/job/{job_id}")
async def claw_job(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return svc.serialize_job(job)


@router.get("/sessions")
async def claw_sessions(limit: int = 20):
    rt = ClawRuntime()
    return {"sessions": rt.list_sessions(limit=limit)}


@router.post("/sessions/clear")
async def claw_clear_sessions():
    rt = ClawRuntime()
    cleared = rt.clear_sessions()
    return {"cleared": cleared}


@router.post("/skills/port")
async def claw_port_skills():
    from services.runtimes.claw_skill_adapter import port_bundled_luminara_skills

    paths = port_bundled_luminara_skills()
    return {"ported": {k: str(v) for k, v in paths.items()}}
