"""Marketing swarm API — kyegomez/swarms workflows."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services import swarm_service as svc

router = APIRouter(prefix="/swarms", tags=["swarms"])


class WeeklyIntelRequest(BaseModel):
    profile_id: str
    connector_data: Dict[str, Any] = Field(default_factory=dict)


class DraftEmailRequest(BaseModel):
    profile_id: str
    lead: Dict[str, Any]
    business_dna: Dict[str, Any] = Field(default_factory=dict)


class LeadPipelineRequest(BaseModel):
    profile_id: str
    businesses: List[str] = Field(..., min_length=1)
    business_dna: Dict[str, Any] = Field(default_factory=dict)


class StrategyRequest(BaseModel):
    profile_id: str
    objective: str
    business_dna: Dict[str, Any] = Field(default_factory=dict)


class RouteRequest(BaseModel):
    profile_id: str
    task: str
    business_dna: Dict[str, Any] = Field(default_factory=dict)
    connector_data: Optional[Dict[str, Any]] = None
    businesses: Optional[List[str]] = None


def _load_dna(data: dict):
    if not data:
        return None
    try:
        from business_dna_schema.schema import BusinessDNA

        return BusinessDNA.model_validate(data)
    except Exception:
        return type("DNA", (), data)()


def _load_lead(data: dict):
    from services.lead_gen.models import LeadCandidate

    return LeadCandidate(
        business_name=data.get("business_name", "Prospect"),
        website=data.get("website", "https://example.com"),
        location=data.get("location", ""),
        industry=data.get("industry", ""),
        fit_score=float(data.get("fit_score", 7)),
        fit_reasoning=data.get("fit_reasoning", data.get("research_notes", "")),
        phone=data.get("phone"),
    )


@router.post("/weekly-intel")
async def weekly_intel(body: WeeklyIntelRequest):
    job_id = svc.start_weekly_intel(body.profile_id, body.connector_data)
    return {"job_id": job_id, "status": "running"}


@router.post("/draft-email")
async def draft_email(body: DraftEmailRequest):
    lead = _load_lead(body.lead)
    dna = _load_dna(body.business_dna)
    job_id = svc.start_draft_email(body.profile_id, lead, dna)
    return {"job_id": job_id, "status": "running"}


@router.post("/lead-pipeline")
async def lead_pipeline(body: LeadPipelineRequest):
    dna = _load_dna(body.business_dna)
    job_id = svc.start_lead_pipeline(body.profile_id, body.businesses, dna)
    return {"job_id": job_id, "status": "running"}


@router.post("/strategy")
async def strategy(body: StrategyRequest):
    dna = _load_dna(body.business_dna)
    job_id = svc.start_strategy(body.profile_id, body.objective, dna)
    return {"job_id": job_id, "status": "running"}


@router.post("/route")
async def route(body: RouteRequest):
    dna = _load_dna(body.business_dna)
    job_id = svc.start_route(
        body.profile_id,
        body.task,
        dna,
        connector_data=body.connector_data,
        businesses=body.businesses,
    )
    return {"job_id": job_id, "status": "running"}


@router.get("/status")
async def status():
    return svc.get_status()


@router.get("/learnings")
async def learnings(profile_id: str, limit: int = 20):
    return {"profile_id": profile_id, "learnings": svc.get_learnings(profile_id, limit)}


@router.get("/sessions")
async def sessions(limit: int = 20):
    return {"sessions": svc.list_sessions(limit)}


@router.get("/job/{job_id}")
async def job(job_id: str):
    j = svc.get_job(job_id)
    if not j:
        raise HTTPException(status_code=404, detail="Job not found")
    return j
