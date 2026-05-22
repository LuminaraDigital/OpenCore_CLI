"""Pydantic request/response models."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    ollama: bool = False
    qdrant: bool = False
    hermes: bool = False


class FullHealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    ollama: Dict[str, Any] = Field(default_factory=dict)
    qdrant: Dict[str, Any] = Field(default_factory=dict)
    hermes: Dict[str, Any] = Field(default_factory=dict)
    obliteratus: Dict[str, Any] = Field(default_factory=dict)
    scheduler_running: bool = False
    database: str = "ok"


class BootstrapRequest(BaseModel):
    force: bool = False


class PullModelRequest(BaseModel):
    model: str = Field(..., description="Ollama model tag to pull")


class OllamaHostRequest(BaseModel):
    """Remote or local Ollama root URL (not /v1 — normalized server-side)."""

    host: str = Field(
        ...,
        description="e.g. http://195.35.22.178:11434 or http://vps:8000 for OLOL proxy",
    )


class CreateProfileRequest(BaseModel):
    data: Dict[str, Any] = Field(default_factory=dict)


class BusinessDnaSaveRequest(BaseModel):
    profile_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)


class ApprovalRejectRequest(BaseModel):
    reason: Optional[str] = None


class ApprovalEditRequest(BaseModel):
    payload: Dict[str, Any]
    note: Optional[str] = None


class ResearchIcpRequest(BaseModel):
    profile_id: str


class BatchResearchRequest(BaseModel):
    profile_id: str
    batch_size: int = Field(default=20, ge=1, le=50)


class DraftEmailRequest(BaseModel):
    context: Optional[str] = None
    outreach_goal: Optional[str] = None
    outreach_role_id: Optional[str] = None
    example_messages: Optional[List[str]] = None
    email_template_id: Optional[str] = "outreach_3d"


class BulkApplyTemplateRequest(BaseModel):
    profile_id: str
    template_id: str
    lead_ids: Optional[List[str]] = None
    max_leads: int = Field(default=50, ge=1, le=200)


class SegmentLeadsRequest(BaseModel):
    profile_id: str
    industry: Optional[str] = None
    min_fit: float = Field(default=6.0, ge=0, le=10)
    stage: Optional[str] = None
    warm_only: bool = False
    exclude_suppressed: bool = True


class ScheduleFollowupsRequest(BaseModel):
    profile_id: str
    lead_ids: Optional[List[str]] = None


class ScoreConversationRequest(BaseModel):
    transcript: Optional[str] = None
    thread: Optional[List[Dict[str, Any]]] = None


class GenerateSequenceRequest(BaseModel):
    sequence_length: int = Field(default=5, ge=2, le=7)


class ApplyEmailVariantRequest(BaseModel):
    angle: str
    markdown: str
    subject_variants: Optional[List[str]] = None


class IntakeBusinessRequest(BaseModel):
    website: str = ""
    business_name: str = ""
    location: str = ""
    industry: str = ""
    auto_draft: bool = True


class SetEmailTemplateRequest(BaseModel):
    template_id: str = "outreach_3d"


class BulkApproveEmailsRequest(BaseModel):
    profile_id: str
    lead_ids: Optional[List[str]] = None


class RecordEngagementRequest(BaseModel):
    step_index: int = Field(ge=1, le=10)
    event_type: Literal["open", "click", "reply", "bounce", "unsubscribe", "sent"]


class SuppressLeadRequest(BaseModel):
    reason: Literal["bounce", "unsubscribe", "manual", "complaint"] = "manual"


class ApplyTemplateRequest(BaseModel):
    template_id: str


class CampaignPreviewRequest(BaseModel):
    profile_id: str
    template_id: str
    lead_ids: Optional[List[str]] = None
    max_leads: int = Field(default=20, ge=1, le=50)


class DomainDoctorRequest(BaseModel):
    email: str


class ValidateTemplateRequest(BaseModel):
    template_text: str


class BlacklistMutationRequest(BaseModel):
    email: Optional[str] = None
    domain: Optional[str] = None


class AssignIndustryCampaignsRequest(BaseModel):
    profile_id: str


class LaunchAbTestRequest(BaseModel):
    profile_id: str
    lead_ids: List[str]
    variant_a_template: str = "trades"
    variant_b_template: str = "legal"
    name: str = "Sequence A/B"


class LeadStatusUpdate(BaseModel):
    status: Optional[
        Literal[
            "new",
            "researched",
            "drafted",
            "approved",
            "sent",
            "replied",
            "scored",
            "meeting_booked",
            "contacted",
            "booked",
            "closed",
            "lost",
        ]
    ] = None
    stage: Optional[
        Literal[
            "RESEARCHED",
            "DRAFTED",
            "APPROVED",
            "SENT",
            "REPLIED",
            "SCORED",
            "MEETING_BOOKED",
            "CLOSED",
            "LOST",
        ]
    ] = None
    notes: Optional[str] = None


class ConnectorConnectRequest(BaseModel):
    profile_id: str
    redirect_uri: Optional[str] = None


class EmailConnectRequest(BaseModel):
    profile_id: str
    platform: str
    api_key: Optional[str] = None


class SyncRequest(BaseModel):
    profile_id: Optional[str] = None


class GenerateReportRequest(BaseModel):
    profile_id: str
    report_type: str = "weekly_intel"


class ResetProfileRequest(BaseModel):
    profile_id: str
    confirm: bool = False
