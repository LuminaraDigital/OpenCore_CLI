"""Permission guard governance tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from services.approval_models import ApprovalStatus, ApprovalType
from services.approval_store import ApprovalStore
from services.audit_log import get_log
from services.security.permission_guard import PermissionGuard


class _MemStore(ApprovalStore):
    def __init__(self) -> None:
        self._rows = {}

    def create(self, **kwargs):
        rid = kwargs.get("id", "ap-1")
        row = MagicMock()
        row.id = rid
        row.type = kwargs["type"]
        row.title = kwargs["title"]
        row.description = kwargs.get("description", "")
        row.status = kwargs.get("status", ApprovalStatus.PENDING.value)
        row.payload = kwargs.get("payload", {})
        row.profile_id = kwargs.get("profile_id", "default")
        row.risk_level = kwargs.get("risk_level", "LOW")
        self._rows[rid] = row
        return row

    def get(self, approval_id: str):
        return self._rows.get(approval_id)

    def update(self, approval_id: str, **kwargs):
        row = self._rows.get(approval_id)
        if not row:
            return None
        for k, v in kwargs.items():
            setattr(row, k, v)
        return row

    def list_pending(self, profile_id=None):
        return [r for r in self._rows.values() if r.status == ApprovalStatus.PENDING.value]


def test_blocks_unapproved_action(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    store = _MemStore()
    store.create(
        id="ap-1",
        type=ApprovalType.SEND_EMAIL.value,
        title="Send",
        description="",
        status=ApprovalStatus.PENDING.value,
        profile_id="default",
    )
    guard = PermissionGuard(store)
    with pytest.raises(PermissionError, match="not approved"):
        guard.assert_can_execute("ap-1", actor="tester")

    entries = get_log("default", limit=5)
    assert any(e.action_type == "BLOCKED_ACTION" for e in entries)


def test_allows_approved_action(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    store = _MemStore()
    store.create(
        id="ap-2",
        type=ApprovalType.GENERATE_REPORT.value,
        title="Report",
        description="",
        status=ApprovalStatus.APPROVED.value,
        profile_id="default",
    )
    guard = PermissionGuard(store)
    guard.assert_can_execute("ap-2", actor="tester")
