"""Full approval lifecycle: create → edit → approve → execute → audit."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from business_dna_schema.schema import BusinessDNA
from services.approval_models import ApprovalStatus, ApprovalType, RiskLevel
from services.approval_service import ApprovalService
from services.audit_log import get_log
from services.in_memory_approval_store import InMemoryApprovalStore


@pytest.fixture
def governance_home(tmp_path, monkeypatch):
    home = tmp_path / ".luminara"
    home.mkdir()
    monkeypatch.setenv("HERMES_HOME", str(home))
    return home


@pytest.fixture
def dna():
    return BusinessDNA.model_validate(
        {
            "profile_id": "gov-test",
            "identity": {
                "business_name": "Test Agency",
                "website": "https://example.com",
                "industry": "Marketing",
            },
            "approval": {
                "require_approval_for_emails": True,
                "auto_approve_reports": False,
            },
        }
    )


def test_approval_lifecycle_create_edit_execute_audit(governance_home, dna):
    store = InMemoryApprovalStore()
    svc = ApprovalService(store)

    row = svc.create_approval(
        ApprovalType.SEND_EMAIL.value,
        title="Outreach to Harbour Dental",
        description="First-touch cold email",
        payload={
            "to": "owner@harbourdental.example.au",
            "subject": "Quick idea",
            "body": "Original draft body for review.",
        },
        risk_level=RiskLevel.MEDIUM.value,
        profile_id=dna.profile_id,
    )
    assert row.status == ApprovalStatus.PENDING.value
    assert row.risk_level == RiskLevel.MEDIUM.value

    pending = svc.get_pending(dna.profile_id)
    assert len(pending) == 1
    assert pending[0].id == row.id

    assert not svc.check_auto_approve(row, dna)

    edited = svc.approve(
        row.id,
        editor_note="Tweaked CTA",
        edited_payload={
            "to": "owner@harbourdental.example.au",
            "subject": "Melbourne dental — quick idea",
            "body": "Edited body with a sharper CTA.",
        },
        actor="user@test",
    )
    assert edited
    assert edited.status == ApprovalStatus.APPROVED_WITH_EDITS.value

    result = svc.execute(row.id, actor="user@test")
    assert result.success
    assert result.detail.get("stub") or result.detail.get("queued")

    updated = store.get(row.id)
    assert updated.status == ApprovalStatus.EXECUTED.value

    logs = get_log(dna.profile_id, limit=20)
    actions = {e.action_type for e in logs}
    assert "approval.created" in actions
    assert "approval.approved" in actions
    assert "approval.execute" in actions

    history = store.list_history(profile_id=dna.profile_id)
    assert any(h.id == row.id for h in history)


def test_never_auto_approve_budget_change(governance_home, dna):
    store = InMemoryApprovalStore()
    svc = ApprovalService(store)
    row = svc.create_approval(
        ApprovalType.CHANGE_BUDGET.value,
        title="Raise campaign budget",
        description="Increase daily spend",
        payload={"campaign_id": "123", "new_budget": 500},
        profile_id=dna.profile_id,
    )
    assert not svc.check_auto_approve(row, dna)
    safe = svc.approve_all_safe(dna.profile_id)
    assert safe["approved_count"] == 0


def test_expire_old_pending(governance_home, dna):
    from datetime import datetime, timedelta, timezone

    store = InMemoryApprovalStore()
    svc = ApprovalService(store)
    row = svc.create_approval(
        ApprovalType.RESEARCH_LEAD.value,
        "ICP batch",
        "Research 20 leads",
        {"profile_id": dna.profile_id},
        profile_id=dna.profile_id,
    )
    row.created_at = datetime.now(timezone.utc) - timedelta(days=10)
    store._rows[row.id] = row
    expired = svc.expire_old(days=7)
    assert expired == 1
    assert store.get(row.id).status == ApprovalStatus.EXPIRED.value
