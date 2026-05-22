"""Approval governance domain models."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


class ApprovalType(str, enum.Enum):
    SEND_EMAIL = "SEND_EMAIL"
    SEND_BULK_EMAILS = "SEND_BULK_EMAILS"
    PUBLISH_CONTENT = "PUBLISH_CONTENT"
    CHANGE_AD = "CHANGE_AD"
    CHANGE_BUDGET = "CHANGE_BUDGET"
    GENERATE_REPORT = "GENERATE_REPORT"
    RESEARCH_LEAD = "RESEARCH_LEAD"
    UPDATE_WEBSITE = "UPDATE_WEBSITE"


class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    APPROVED_WITH_EDITS = "approved_with_edits"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"
    FAILED = "failed"


class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass
class ApprovalRecord:
    id: str
    type: str
    title: str
    description: str
    status: str
    payload: Dict[str, Any]
    profile_id: Optional[str] = None
    risk_level: str = RiskLevel.MEDIUM.value
    created_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    note: Optional[str] = None


@dataclass
class ExecutionResult:
    success: bool
    detail: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


DEFAULT_RISK_BY_TYPE: Dict[str, RiskLevel] = {
    ApprovalType.SEND_EMAIL.value: RiskLevel.MEDIUM,
    ApprovalType.SEND_BULK_EMAILS.value: RiskLevel.HIGH,
    ApprovalType.PUBLISH_CONTENT.value: RiskLevel.MEDIUM,
    ApprovalType.CHANGE_AD.value: RiskLevel.HIGH,
    ApprovalType.CHANGE_BUDGET.value: RiskLevel.HIGH,
    ApprovalType.GENERATE_REPORT.value: RiskLevel.LOW,
    ApprovalType.RESEARCH_LEAD.value: RiskLevel.LOW,
    ApprovalType.UPDATE_WEBSITE.value: RiskLevel.MEDIUM,
}

NEVER_AUTO_APPROVE = frozenset(
    {
        ApprovalType.CHANGE_BUDGET.value,
        ApprovalType.SEND_BULK_EMAILS.value,
        ApprovalType.CHANGE_AD.value,
        ApprovalType.UPDATE_WEBSITE.value,
    }
)

SAFE_AUTO_APPROVE_TYPES = frozenset(
    {
        ApprovalType.GENERATE_REPORT.value,
        ApprovalType.RESEARCH_LEAD.value,
    }
)
