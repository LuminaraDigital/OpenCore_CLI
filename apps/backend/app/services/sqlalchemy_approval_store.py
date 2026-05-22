"""SQLAlchemy-backed ApprovalStore."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import Approval, ApprovalStatus
from services.approval_models import ApprovalRecord


def _to_record(row: Approval) -> ApprovalRecord:
    try:
        payload = json.loads(row.payload or "{}")
    except json.JSONDecodeError:
        payload = {"raw": row.payload}
    return ApprovalRecord(
        id=row.id,
        type=row.type,
        title=row.title,
        description=row.description or "",
        status=row.status,
        payload=payload,
        profile_id=row.profile_id,
        risk_level=getattr(row, "risk_level", None) or "MEDIUM",
        created_at=row.created_at,
        resolved_at=row.resolved_at,
        resolved_by=row.resolved_by,
        note=row.note,
    )


class SqlAlchemyApprovalStore:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        type: str,
        title: str,
        description: str,
        payload: dict,
        profile_id: Optional[str],
        status: str,
        risk_level: str,
    ) -> ApprovalRecord:
        from app.db.repositories import _new_id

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
        self.db.add(row)
        self.db.flush()
        return _to_record(row)

    def get(self, approval_id: str) -> Optional[ApprovalRecord]:
        row = self.db.get(Approval, approval_id)
        return _to_record(row) if row else None

    def update(
        self,
        approval_id: str,
        *,
        status: Optional[str] = None,
        payload: Optional[dict] = None,
        resolved_by: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Optional[ApprovalRecord]:
        row = self.db.get(Approval, approval_id)
        if not row:
            return None
        if status is not None:
            row.status = status
            if status != ApprovalStatus.PENDING.value:
                row.resolved_at = datetime.now(timezone.utc)
        if payload is not None:
            row.payload = json.dumps(payload, ensure_ascii=False)
        if resolved_by is not None:
            row.resolved_by = resolved_by
        if note is not None:
            row.note = note
        self.db.flush()
        return _to_record(row)

    def list_pending(self, profile_id: Optional[str] = None) -> List[ApprovalRecord]:
        q = select(Approval).where(Approval.status == ApprovalStatus.PENDING.value)
        if profile_id:
            q = q.where(Approval.profile_id == profile_id)
        q = q.order_by(desc(Approval.created_at))
        return [_to_record(r) for r in self.db.scalars(q).all()]

    def list_history(
        self, profile_id: Optional[str] = None, limit: int = 50
    ) -> List[ApprovalRecord]:
        q = select(Approval).where(Approval.status != ApprovalStatus.PENDING.value)
        if profile_id:
            q = q.where(Approval.profile_id == profile_id)
        q = q.order_by(desc(Approval.resolved_at)).limit(limit)
        return [_to_record(r) for r in self.db.scalars(q).all()]

    def list_expired_candidates(self, older_than_days: int) -> List[ApprovalRecord]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
        q = (
            select(Approval)
            .where(Approval.status == ApprovalStatus.PENDING.value)
            .where(Approval.created_at < cutoff)
        )
        return [_to_record(r) for r in self.db.scalars(q).all()]
