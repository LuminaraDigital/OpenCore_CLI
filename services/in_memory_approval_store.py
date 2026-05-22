"""In-memory approval store for tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from services.approval_models import ApprovalRecord, ApprovalStatus
from services.approval_store import ApprovalStore


class InMemoryApprovalStore:
    def __init__(self) -> None:
        self._rows: Dict[str, ApprovalRecord] = {}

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
        row = ApprovalRecord(
            id=str(uuid.uuid4()),
            type=type,
            title=title,
            description=description,
            status=status,
            payload=payload,
            profile_id=profile_id,
            risk_level=risk_level,
            created_at=datetime.now(timezone.utc),
        )
        self._rows[row.id] = row
        return row

    def get(self, approval_id: str) -> Optional[ApprovalRecord]:
        return self._rows.get(approval_id)

    def update(
        self,
        approval_id: str,
        *,
        status: Optional[str] = None,
        payload: Optional[dict] = None,
        resolved_by: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Optional[ApprovalRecord]:
        row = self._rows.get(approval_id)
        if not row:
            return None
        if status is not None:
            row.status = status
            if status != ApprovalStatus.PENDING.value:
                row.resolved_at = datetime.now(timezone.utc)
        if payload is not None:
            row.payload = payload
        if resolved_by is not None:
            row.resolved_by = resolved_by
        if note is not None:
            row.note = note
        return row

    def list_pending(self, profile_id: Optional[str] = None) -> List[ApprovalRecord]:
        rows = [r for r in self._rows.values() if r.status == ApprovalStatus.PENDING.value]
        if profile_id:
            rows = [r for r in rows if r.profile_id == profile_id]
        return sorted(rows, key=lambda r: r.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

    def list_history(
        self, profile_id: Optional[str] = None, limit: int = 50
    ) -> List[ApprovalRecord]:
        rows = [r for r in self._rows.values() if r.status != ApprovalStatus.PENDING.value]
        if profile_id:
            rows = [r for r in rows if r.profile_id == profile_id]
        rows.sort(key=lambda r: r.resolved_at or r.created_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        return rows[:limit]

    def list_expired_candidates(self, older_than_days: int) -> List[ApprovalRecord]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
        return [
            r
            for r in self._rows.values()
            if r.status == ApprovalStatus.PENDING.value and r.created_at and r.created_at < cutoff
        ]
