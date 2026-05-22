"""Data access helpers."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import (
    ActionQueueItem,
    ActionQueueStatus,
    Approval,
    ApprovalStatus,
    AuditLog,
    BusinessProfile,
    ConnectorStatusRow,
    Lead,
    LeadStatus,
    Report,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return uuid.uuid4().hex[:16]


# --- Business profiles ---


def upsert_business_profile(
    db: Session, profile_id: str, name: str, json_data: dict
) -> BusinessProfile:
    row = db.get(BusinessProfile, profile_id)
    payload = json.dumps(json_data, ensure_ascii=False)
    if row:
        row.name = name
        row.json_data = payload
        row.updated_at = _utc_now()
    else:
        row = BusinessProfile(
            id=profile_id,
            name=name,
            json_data=payload,
        )
        db.add(row)
    db.flush()
    return row


def list_business_profiles(db: Session) -> List[BusinessProfile]:
    return list(
        db.scalars(
            select(BusinessProfile).order_by(desc(BusinessProfile.updated_at))
        ).all()
    )


def get_business_profile(db: Session, profile_id: str) -> Optional[BusinessProfile]:
    return db.get(BusinessProfile, profile_id)


# --- Approvals ---


def create_approval_row(
    db: Session,
    *,
    type: str,
    title: str,
    description: str,
    payload: dict,
    profile_id: Optional[str] = None,
    status: str = ApprovalStatus.PENDING.value,
    risk_level: str = "MEDIUM",
) -> Approval:
    row = Approval(
        id=_new_id(),
        type=type,
        title=title,
        description=description,
        payload=json.dumps(payload, ensure_ascii=False),
        profile_id=profile_id,
        status=status,
        risk_level=risk_level,
    )
    db.add(row)
    db.flush()
    return row


def list_pending_approvals(db: Session) -> List[Approval]:
    return list(
        db.scalars(
            select(Approval)
            .where(Approval.status == ApprovalStatus.PENDING.value)
            .order_by(desc(Approval.created_at))
        ).all()
    )


def list_approval_history(db: Session, limit: int = 50) -> List[Approval]:
    return list(
        db.scalars(
            select(Approval)
            .where(Approval.status != ApprovalStatus.PENDING.value)
            .order_by(desc(Approval.resolved_at))
            .limit(limit)
        ).all()
    )


def get_approval(db: Session, approval_id: str) -> Optional[Approval]:
    return db.get(Approval, approval_id)


def resolve_approval(
    db: Session,
    approval_id: str,
    *,
    status: str,
    resolved_by: str,
    note: Optional[str] = None,
    payload: Optional[dict] = None,
) -> Optional[Approval]:
    row = get_approval(db, approval_id)
    if not row:
        return None
    row.status = status
    row.resolved_at = _utc_now()
    row.resolved_by = resolved_by
    row.note = note
    if payload is not None:
        row.payload = json.dumps(payload, ensure_ascii=False)
    db.flush()
    return row


# --- Leads ---


def create_lead(
    db: Session,
    *,
    profile_id: str,
    business_name: str,
    website: str = "",
    fit_score: Optional[float] = None,
    research_notes: Optional[str] = None,
) -> Lead:
    row = Lead(
        id=_new_id(),
        profile_id=profile_id,
        business_name=business_name,
        website=website,
        fit_score=fit_score,
        research_notes=research_notes,
        status=LeadStatus.NEW.value,
    )
    db.add(row)
    db.flush()
    return row


def list_leads(
    db: Session, profile_id: Optional[str] = None, min_fit: Optional[float] = None
) -> List[Lead]:
    q = select(Lead).order_by(desc(Lead.fit_score), desc(Lead.updated_at))
    if profile_id:
        q = q.where(Lead.profile_id == profile_id)
    if min_fit is not None:
        q = q.where(Lead.fit_score >= min_fit)
    return list(db.scalars(q).all())


def get_lead(db: Session, lead_id: str) -> Optional[Lead]:
    return db.get(Lead, lead_id)


def update_lead(db: Session, lead_id: str, **fields: Any) -> Optional[Lead]:
    row = get_lead(db, lead_id)
    if not row:
        return None
    for key, value in fields.items():
        if hasattr(row, key) and value is not None:
            setattr(row, key, value)
    row.updated_at = _utc_now()
    db.flush()
    return row


def pipeline_summary(db: Session, profile_id: Optional[str] = None) -> Dict[str, int]:
    leads = list_leads(db, profile_id=profile_id)
    summary = {s.value: 0 for s in LeadStatus}
    for lead in leads:
        summary[lead.status] = summary.get(lead.status, 0) + 1
    return summary


# --- Action queue ---


def list_action_queue(
    db: Session, profile_id: Optional[str] = None, open_only: bool = True
) -> List[ActionQueueItem]:
    q = select(ActionQueueItem).order_by(
        desc(ActionQueueItem.impact_score), desc(ActionQueueItem.created_at)
    )
    if profile_id:
        q = q.where(ActionQueueItem.profile_id == profile_id)
    if open_only:
        q = q.where(ActionQueueItem.status == ActionQueueStatus.OPEN.value)
    return list(db.scalars(q).all())


def dismiss_action(db: Session, action_id: str) -> bool:
    row = db.get(ActionQueueItem, action_id)
    if not row:
        return False
    row.status = ActionQueueStatus.DISMISSED.value
    db.flush()
    return True


def add_action_item(
    db: Session,
    *,
    profile_id: str,
    type: str,
    title: str,
    description: str,
    impact_score: float = 0.0,
) -> ActionQueueItem:
    row = ActionQueueItem(
        id=_new_id(),
        profile_id=profile_id,
        type=type,
        title=title,
        description=description,
        impact_score=impact_score,
    )
    db.add(row)
    db.flush()
    return row


# --- Reports ---


def save_report(
    db: Session,
    *,
    profile_id: str,
    content_md: str,
    report_type: str = "weekly_intel",
) -> Report:
    row = Report(
        id=_new_id(),
        profile_id=profile_id,
        report_type=report_type,
        content_md=content_md,
    )
    db.add(row)
    db.flush()
    return row


def latest_report(
    db: Session, profile_id: Optional[str] = None, report_type: str = "weekly_intel"
) -> Optional[Report]:
    q = select(Report).where(Report.report_type == report_type)
    if profile_id:
        q = q.where(Report.profile_id == profile_id)
    q = q.order_by(desc(Report.created_at)).limit(1)
    return db.scalars(q).first()


def list_reports(db: Session, profile_id: Optional[str] = None, limit: int = 20) -> List[Report]:
    q = select(Report).order_by(desc(Report.created_at)).limit(limit)
    if profile_id:
        q = q.where(Report.profile_id == profile_id)
    return list(db.scalars(q).all())


def get_report(db: Session, report_id: str) -> Optional[Report]:
    return db.get(Report, report_id)


# --- Connectors ---


def upsert_connector(
    db: Session,
    *,
    profile_id: str,
    connector_name: str,
    auth_status: str,
    config: Optional[dict] = None,
    last_sync: Optional[datetime] = None,
) -> ConnectorStatusRow:
    existing = db.scalars(
        select(ConnectorStatusRow).where(
            ConnectorStatusRow.profile_id == profile_id,
            ConnectorStatusRow.connector_name == connector_name,
        )
    ).first()
    payload = json.dumps(config or {}, ensure_ascii=False)
    if existing:
        existing.auth_status = auth_status
        existing.config_json = payload
        if last_sync:
            existing.last_sync = last_sync
        row = existing
    else:
        row = ConnectorStatusRow(
            id=_new_id(),
            profile_id=profile_id,
            connector_name=connector_name,
            auth_status=auth_status,
            config_json=payload,
            last_sync=last_sync,
        )
        db.add(row)
    db.flush()
    return row


def list_connectors(db: Session, profile_id: str) -> List[ConnectorStatusRow]:
    return list(
        db.scalars(
            select(ConnectorStatusRow).where(
                ConnectorStatusRow.profile_id == profile_id
            )
        ).all()
    )


# --- Audit ---


def write_audit(
    db: Session,
    *,
    action_type: str,
    actor: str = "system",
    payload_summary: str = "",
    outcome: str = "ok",
    profile_id: Optional[str] = None,
    approval_id: Optional[str] = None,
) -> AuditLog:
    row = AuditLog(
        id=_new_id(),
        action_type=action_type,
        actor=actor,
        payload_summary=payload_summary,
        outcome=outcome,
        profile_id=profile_id,
        approval_id=approval_id,
    )
    db.add(row)
    db.flush()
    return row
