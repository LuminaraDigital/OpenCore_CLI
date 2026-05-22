"""Storage protocol for approvals (SQL or in-memory)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol

from services.approval_models import ApprovalRecord


class ApprovalStore(Protocol):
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
    ) -> ApprovalRecord: ...

    def get(self, approval_id: str) -> Optional[ApprovalRecord]: ...

    def update(
        self,
        approval_id: str,
        *,
        status: Optional[str] = None,
        payload: Optional[dict] = None,
        resolved_by: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Optional[ApprovalRecord]: ...

    def list_pending(self, profile_id: Optional[str] = None) -> List[ApprovalRecord]: ...

    def list_history(
        self, profile_id: Optional[str] = None, limit: int = 50
    ) -> List[ApprovalRecord]: ...

    def list_expired_candidates(self, older_than_days: int) -> List[ApprovalRecord]: ...
