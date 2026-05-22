"""Canonical Business DNA schema for Luminara Agent client profiles."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

BusinessType = Literal["SME", "Agency", "Freelancer", "Enterprise"]
PrimaryMarket = Literal["Australia", "Southeast Asia", "Both"]
BrandTone = Literal["Professional", "Conversational", "Bold", "Empathetic", "Technical"]
PrimaryGoal = Literal[
    "Lead Generation",
    "Brand Awareness",
    "Revenue Growth",
    "Client Retention",
    "Market Expansion",
]
EmailPlatform = Literal["Mailchimp", "ActiveCampaign", "Klaviyo", "HubSpot", "Other"]
DnaChunkType = Literal["identity", "icp", "services", "brand_voice", "goals"]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Identity(BaseModel):
    business_name: str
    trading_name: Optional[str] = None
    website: str
    industry: str
    business_type: BusinessType = "SME"
    founded_year: Optional[int] = None
    locations_served: List[str] = Field(default_factory=list)
    primary_market: PrimaryMarket = "Australia"


class ServicesAndOffers(BaseModel):
    core_services: List[str] = Field(default_factory=list)
    flagship_offer: str = ""
    price_range: str = ""
    unique_selling_point: str = ""


class IdealClientProfile(BaseModel):
    target_industries: List[str] = Field(default_factory=list)
    target_business_size: str = ""
    target_revenue: Optional[str] = None
    target_roles: List[str] = Field(default_factory=list)
    pain_points: List[str] = Field(default_factory=list)
    trigger_events: List[str] = Field(default_factory=list)
    geographic_focus: List[str] = Field(default_factory=list)


class BrandVoice(BaseModel):
    tone: BrandTone = "Professional"
    personality_words: List[str] = Field(default_factory=list)
    avoid_words: List[str] = Field(default_factory=list)
    sample_tagline: Optional[str] = None


class GoalsAndKpis(BaseModel):
    primary_goal: PrimaryGoal = "Lead Generation"
    monthly_lead_target: Optional[int] = None
    target_cpl: Optional[float] = None
    target_roas: Optional[float] = None
    key_conversion_event: str = "Book a call"


class ApprovalRules(BaseModel):
    auto_approve_reports: bool = True
    require_approval_for_emails: bool = True
    require_approval_for_ad_changes: bool = True
    require_approval_for_content_publish: bool = True
    approval_contacts: List[str] = Field(default_factory=list)


class ConnectedTools(BaseModel):
    ga4_property_id: Optional[str] = None
    google_ads_customer_id: Optional[str] = None
    search_console_property: Optional[str] = None
    email_platform: Optional[EmailPlatform] = None
    crm: Optional[str] = None


class BusinessDNA(BaseModel):
    """Structured client Business DNA — single source of truth for personalisation."""

    identity: Identity
    services: ServicesAndOffers = Field(default_factory=ServicesAndOffers)
    icp: IdealClientProfile = Field(default_factory=IdealClientProfile)
    brand_voice: BrandVoice = Field(default_factory=BrandVoice)
    goals: GoalsAndKpis = Field(default_factory=GoalsAndKpis)
    approval: ApprovalRules = Field(default_factory=ApprovalRules)
    connected_tools: ConnectedTools = Field(default_factory=ConnectedTools)

    profile_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=_utc_now)
    updated_at: datetime = Field(default_factory=_utc_now)
    onboarding_complete: bool = False
    luminara_notes: List[str] = Field(default_factory=list)

    @field_validator("profile_id")
    @classmethod
    def _strip_profile_id(cls, value: str) -> str:
        text = (value or "").strip()
        if not text:
            return str(uuid.uuid4())
        return text

    def touch(self) -> None:
        """Refresh ``updated_at`` after manual field edits."""
        self.updated_at = _utc_now()

    @classmethod
    def from_flat_dict(cls, data: dict) -> "BusinessDNA":
        """Build from a flat dict (API / YAML) or nested section dicts."""
        if any(key in data for key in ("identity", "services", "icp")):
            return cls.model_validate(data)

        nested = {
            "identity": {
                k: data[k]
                for k in (
                    "business_name",
                    "trading_name",
                    "website",
                    "industry",
                    "business_type",
                    "founded_year",
                    "locations_served",
                    "primary_market",
                )
                if k in data
            },
            "services": {
                k: data[k]
                for k in (
                    "core_services",
                    "flagship_offer",
                    "price_range",
                    "unique_selling_point",
                )
                if k in data
            },
            "icp": {
                k: data[k]
                for k in (
                    "target_industries",
                    "target_business_size",
                    "target_revenue",
                    "target_roles",
                    "pain_points",
                    "trigger_events",
                    "geographic_focus",
                )
                if k in data
            },
            "brand_voice": {
                k: data[k]
                for k in ("tone", "personality_words", "avoid_words", "sample_tagline")
                if k in data
            },
            "goals": {
                k: data[k]
                for k in (
                    "primary_goal",
                    "monthly_lead_target",
                    "target_cpl",
                    "target_roas",
                    "key_conversion_event",
                )
                if k in data
            },
            "approval": {
                k: data[k]
                for k in (
                    "auto_approve_reports",
                    "require_approval_for_emails",
                    "require_approval_for_ad_changes",
                    "require_approval_for_content_publish",
                    "approval_contacts",
                )
                if k in data
            },
            "connected_tools": {
                k: data[k]
                for k in (
                    "ga4_property_id",
                    "google_ads_customer_id",
                    "search_console_property",
                    "email_platform",
                    "crm",
                )
                if k in data
            },
        }
        meta_keys = {
            "profile_id",
            "created_at",
            "updated_at",
            "onboarding_complete",
            "luminara_notes",
        }
        for key in meta_keys:
            if key in data:
                nested[key] = data[key]
        return cls.model_validate(nested)

    def to_flat_dict(self) -> dict:
        """Serialize to a flat dict for storage APIs."""
        out = self.model_dump(mode="json")
        flat: dict = {}
        for section in ("identity", "services", "icp", "brand_voice", "goals", "approval", "connected_tools"):
            flat.update(out.pop(section, {}))
        flat.update(out)
        return flat
