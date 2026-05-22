"""Luminara approval governance service."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from business_dna_schema.schema import BusinessDNA

from services.approval_models import (
    DEFAULT_RISK_BY_TYPE,
    NEVER_AUTO_APPROVE,
    SAFE_AUTO_APPROVE_TYPES,
    ApprovalRecord,
    ApprovalStatus,
    ApprovalType,
    ExecutionResult,
    RiskLevel,
)
from services.approval_store import ApprovalStore
from services.audit_log import log_action
from services.budget_guard import BudgetGuard
from services.executors import get_executor_registry
from services.security.permission_guard import PermissionGuard

logger = logging.getLogger(__name__)


class ApprovalService:
    """Paperclip-inspired approval inbox orchestration."""

    def __init__(self, store: ApprovalStore, *, budget_guard: Optional[BudgetGuard] = None) -> None:
        self.store = store
        self.budget = budget_guard or BudgetGuard()
        self.executors = get_executor_registry()
        self.permission_guard = PermissionGuard(self.store, budget_guard=self.budget)

    def create_approval(
        self,
        type: str,
        title: str,
        description: str,
        payload: dict,
        risk_level: Optional[str] = None,
        *,
        profile_id: Optional[str] = None,
        employee_name: Optional[str] = None,
        estimated_cost_usd: float = 0.0,
    ) -> ApprovalRecord:
        risk = risk_level or DEFAULT_RISK_BY_TYPE.get(type, RiskLevel.MEDIUM).value
        row = self.store.create(
            type=type,
            title=title,
            description=description,
            payload=payload,
            profile_id=profile_id,
            status=ApprovalStatus.PENDING.value,
            risk_level=risk,
        )
        log_action(
            "approval.created",
            actor=employee_name or "system",
            payload_summary=f"{type}: {title}",
            outcome="pending",
            approval_id=row.id,
            profile_id=profile_id,
        )
        if employee_name and estimated_cost_usd > 0:
            if not self.budget.check_budget(employee_name, estimated_cost_usd):
                self.reject(row.id, "Would exceed employee monthly budget", actor="budget_guard")
        return row

    def check_auto_approve(self, approval: ApprovalRecord, dna: Optional[BusinessDNA]) -> bool:
        if approval.status != ApprovalStatus.PENDING.value:
            return approval.status in (
                ApprovalStatus.APPROVED.value,
                ApprovalStatus.APPROVED_WITH_EDITS.value,
            )
        if approval.type in NEVER_AUTO_APPROVE:
            return False
        if approval.risk_level == RiskLevel.HIGH.value:
            return False
        if not dna:
            return False

        rules = dna.approval
        atype = approval.type
        if atype == ApprovalType.GENERATE_REPORT.value:
            return rules.auto_approve_reports
        if atype == ApprovalType.RESEARCH_LEAD.value:
            return True
        if atype == ApprovalType.SEND_EMAIL.value:
            return not rules.require_approval_for_emails
        if atype == ApprovalType.CHANGE_AD.value:
            return not rules.require_approval_for_ad_changes
        if atype == ApprovalType.PUBLISH_CONTENT.value:
            return not rules.require_approval_for_content_publish
        if atype == ApprovalType.CHANGE_BUDGET.value:
            return False
        return False

    def auto_approve_if_eligible(
        self, approval: ApprovalRecord, dna: Optional[BusinessDNA]
    ) -> bool:
        if not self.check_auto_approve(approval, dna):
            return False
        updated = self.store.update(
            approval.id,
            status=ApprovalStatus.APPROVED.value,
            resolved_by="auto",
            note="Auto-approved per Business DNA rules",
        )
        if updated:
            log_action(
                "approval.auto_approved",
                actor="auto",
                payload_summary=approval.title,
                approval_id=approval.id,
                profile_id=approval.profile_id,
            )
        return updated is not None

    def get_pending(self, profile_id: Optional[str] = None) -> List[ApprovalRecord]:
        return self.store.list_pending(profile_id=profile_id)

    def approve(
        self,
        approval_id: str,
        *,
        editor_note: Optional[str] = None,
        edited_payload: Optional[dict] = None,
        actor: str = "user",
    ) -> Optional[ApprovalRecord]:
        status = (
            ApprovalStatus.APPROVED_WITH_EDITS.value
            if edited_payload is not None
            else ApprovalStatus.APPROVED.value
        )
        row = self.store.update(
            approval_id,
            status=status,
            payload=edited_payload,
            resolved_by=actor,
            note=editor_note,
        )
        if row:
            log_action(
                "approval.approved",
                actor=actor,
                payload_summary=row.title,
                approval_id=approval_id,
                profile_id=row.profile_id,
            )
        return row

    def reject(
        self, approval_id: str, reason: str, *, actor: str = "user"
    ) -> Optional[ApprovalRecord]:
        row = self.store.update(
            approval_id,
            status=ApprovalStatus.REJECTED.value,
            resolved_by=actor,
            note=reason,
        )
        if row:
            log_action(
                "approval.rejected",
                actor=actor,
                payload_summary=reason[:200],
                outcome="rejected",
                approval_id=approval_id,
                profile_id=row.profile_id,
            )
        return row

    def execute(
        self,
        approval_id: str,
        *,
        actor: str = "user",
        employee_name: Optional[str] = None,
        estimated_cost_usd: float = 0.05,
    ) -> ExecutionResult:
        approval = self.store.get(approval_id)
        if not approval:
            return ExecutionResult(success=False, error="Approval not found")

        payload = approval.payload or {}
        connector_scopes = payload.get("oauth_scopes")
        if isinstance(connector_scopes, str):
            connector_scopes = [connector_scopes]

        try:
            self.permission_guard.assert_can_execute(
                approval_id,
                actor=actor,
                employee_name=employee_name,
                estimated_cost_usd=estimated_cost_usd,
                connector_scopes=connector_scopes,
            )
        except PermissionError as exc:
            return ExecutionResult(success=False, error=str(exc))

        if approval.status not in (
            ApprovalStatus.APPROVED.value,
            ApprovalStatus.APPROVED_WITH_EDITS.value,
            ApprovalStatus.PENDING.value,
        ):
            return ExecutionResult(
                success=False,
                error=f"Cannot execute approval in status {approval.status}",
            )

        try:
            if approval.type in (
                ApprovalType.GENERATE_REPORT.value,
                ApprovalType.RESEARCH_LEAD.value,
            ):
                result = self._execute_backend_delegated(approval.type, payload)
            else:
                result = self.executors.execute(approval.type, payload)
        except Exception as exc:
            logger.exception("Execution failed for %s", approval_id)
            self.store.update(
                approval_id,
                status=ApprovalStatus.FAILED.value,
                resolved_by=actor,
                note=str(exc),
            )
            log_action(
                "approval.execute",
                actor=actor,
                payload_summary=approval.title,
                outcome="failed",
                approval_id=approval_id,
                profile_id=approval.profile_id,
            )
            return ExecutionResult(success=False, error=str(exc))

        if not result.success:
            self.store.update(
                approval_id,
                status=ApprovalStatus.FAILED.value,
                resolved_by=actor,
                note=result.error,
            )
            log_action(
                "approval.execute",
                actor=actor,
                payload_summary=approval.title,
                outcome="failed",
                approval_id=approval_id,
                profile_id=approval.profile_id,
            )
            return result

        self.store.update(
            approval_id,
            status=ApprovalStatus.EXECUTED.value,
            resolved_by=actor,
            note="Executed successfully",
        )
        if employee_name:
            self.budget.record_spend(employee_name, estimated_cost_usd, approval_id)
        log_action(
            "approval.execute",
            actor=actor,
            payload_summary=approval.title,
            outcome="ok",
            approval_id=approval_id,
            profile_id=approval.profile_id,
        )
        return result

    def approve_all_safe(
        self, profile_id: Optional[str] = None, *, actor: str = "user"
    ) -> Dict[str, Any]:
        approved_ids: List[str] = []
        for row in self.get_pending(profile_id):
            if row.type not in SAFE_AUTO_APPROVE_TYPES:
                continue
            if row.risk_level == RiskLevel.HIGH.value:
                continue
            self.approve(row.id, actor=actor)
            approved_ids.append(row.id)
        return {"approved_count": len(approved_ids), "approval_ids": approved_ids}

    def expire_old(self, days: int = 7) -> int:
        expired = 0
        for row in self.store.list_expired_candidates(days):
            self.store.update(
                row.id,
                status=ApprovalStatus.EXPIRED.value,
                resolved_by="system",
                note=f"Expired after {days} days without action",
            )
            log_action(
                "approval.expired",
                actor="system",
                payload_summary=row.title,
                approval_id=row.id,
                profile_id=row.profile_id,
            )
            expired += 1
        return expired

    def _execute_backend_delegated(self, atype: str, payload: Dict[str, Any]) -> ExecutionResult:
        """Hooks for DB-backed report/lead flows (injected by backend wrapper)."""
        return ExecutionResult(
            success=True,
            detail={"delegated": True, "type": atype, "payload": payload},
        )
