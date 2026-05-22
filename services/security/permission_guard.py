"""Pre-execution permission checks for governed actions."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from hermes_constants import get_hermes_home

from services.approval_models import ApprovalStatus, ApprovalType, SAFE_AUTO_APPROVE_TYPES
from services.approval_store import ApprovalStore
from services.audit_log import log_action
from services.budget_guard import BudgetGuard

logger = logging.getLogger(__name__)

# OAuth scopes required per action type (subset check against stored connector grants).
ACTION_REQUIRED_SCOPES: Dict[str, List[str]] = {
    ApprovalType.CHANGE_AD.value: ["https://www.googleapis.com/auth/adwords"],
    ApprovalType.GENERATE_REPORT.value: [
        "https://www.googleapis.com/auth/analytics.readonly",
        "https://www.googleapis.com/auth/webmasters.readonly",
    ],
    ApprovalType.SEND_EMAIL.value: [],  # API key — no OAuth scope
    ApprovalType.SEND_BULK_EMAILS.value: [],
    ApprovalType.PUBLISH_CONTENT.value: [],
    ApprovalType.RESEARCH_LEAD.value: [],
    ApprovalType.UPDATE_WEBSITE.value: [],
    ApprovalType.CHANGE_BUDGET.value: ["https://www.googleapis.com/auth/adwords"],
}

DEFAULT_ALLOWED_ACTIONS: Set[str] = set(SAFE_AUTO_APPROVE_TYPES) | {
    ApprovalType.SEND_EMAIL.value,
    ApprovalType.PUBLISH_CONTENT.value,
    ApprovalType.RESEARCH_LEAD.value,
    ApprovalType.GENERATE_REPORT.value,
}


def _allowlist_path(profile_id: str) -> Path:
    return get_hermes_home() / "governance" / "execution_allowlist" / f"{profile_id}.json"


def load_execution_allowlist(profile_id: str) -> Set[str]:
    path = _allowlist_path(profile_id)
    if not path.is_file():
        return set(DEFAULT_ALLOWED_ACTIONS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        actions = data.get("allowed_actions") or data.get("actions") or []
        return set(actions) if actions else set(DEFAULT_ALLOWED_ACTIONS)
    except (json.JSONDecodeError, OSError):
        return set(DEFAULT_ALLOWED_ACTIONS)


class PermissionGuard:
    def __init__(
        self,
        store: ApprovalStore,
        *,
        budget_guard: Optional[BudgetGuard] = None,
    ) -> None:
        self.store = store
        self.budget = budget_guard or BudgetGuard()

    def assert_can_execute(
        self,
        approval_id: str,
        *,
        actor: str = "user",
        employee_name: Optional[str] = None,
        estimated_cost_usd: float = 0.0,
        connector_scopes: Optional[List[str]] = None,
    ) -> None:
        """
        Raise PermissionError if any governance check fails.
        Logs BLOCKED_ACTION to the audit trail on failure.
        """
        approval = self.store.get(approval_id)
        if not approval:
            self._block(
                "unknown_approval",
                actor,
                f"Approval not found: {approval_id}",
                approval_id=approval_id,
            )
            raise PermissionError("Approval not found")

        profile_id = approval.profile_id

        if approval.status not in (
            ApprovalStatus.APPROVED.value,
            ApprovalStatus.APPROVED_WITH_EDITS.value,
        ):
            self._block(
                approval.type,
                actor,
                f"Approval status is {approval.status}, expected APPROVED",
                approval_id=approval_id,
                profile_id=profile_id,
            )
            raise PermissionError(f"Action not approved (status={approval.status})")

        allowlist = load_execution_allowlist(profile_id or "default")
        if approval.type not in allowlist:
            self._block(
                approval.type,
                actor,
                f"Action type {approval.type} not on execution allowlist",
                approval_id=approval_id,
                profile_id=profile_id,
            )
            raise PermissionError(f"Action type not allowed for profile: {approval.type}")

        if employee_name and not self.budget.check_budget(employee_name, estimated_cost_usd):
            self._block(
                approval.type,
                actor,
                f"Budget exceeded for {employee_name}",
                approval_id=approval_id,
                profile_id=profile_id,
            )
            raise PermissionError("Employee monthly budget exceeded")

        required = ACTION_REQUIRED_SCOPES.get(approval.type, [])
        if required and connector_scopes is not None:
            granted = set(connector_scopes)
            missing = [s for s in required if s not in granted]
            if missing:
                self._block(
                    approval.type,
                    actor,
                    f"Missing OAuth scopes: {', '.join(missing)}",
                    approval_id=approval_id,
                    profile_id=profile_id,
                )
                raise PermissionError("Insufficient connector OAuth scope")

    def _block(
        self,
        action_type: str,
        actor: str,
        reason: str,
        *,
        approval_id: Optional[str] = None,
        profile_id: Optional[str] = None,
    ) -> None:
        log_action(
            "BLOCKED_ACTION",
            actor=actor,
            payload_summary=f"{action_type}: {reason}"[:500],
            outcome="blocked",
            approval_id=approval_id,
            profile_id=profile_id,
        )
        logger.warning("BLOCKED_ACTION: %s", reason)
