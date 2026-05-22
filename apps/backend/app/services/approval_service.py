"""Backend wrapper around services.approval_service."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.services.sqlalchemy_approval_store import SqlAlchemyApprovalStore
from business_dna_schema.schema import BusinessDNA
from services.approval_models import ApprovalRecord, ApprovalStatus, ApprovalType, ExecutionResult
from services.approval_service import ApprovalService as CoreApprovalService
from services.audit_log import log_action

logger = logging.getLogger(__name__)


class ApprovalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._core = CoreApprovalService(SqlAlchemyApprovalStore(db))

    def create_approval(
        self,
        type: str,
        title: str,
        description: str,
        payload: dict,
        *,
        profile_id: Optional[str] = None,
        requires_review: bool = True,
        risk_level: Optional[str] = None,
        employee_name: Optional[str] = None,
    ):
        row = self._core.create_approval(
            type,
            title,
            description,
            payload,
            risk_level=risk_level,
            profile_id=profile_id,
            employee_name=employee_name,
        )
        if not requires_review:
            self._core.store.update(
                row.id,
                status=ApprovalStatus.APPROVED.value,
                resolved_by="system",
            )
        from app.db import repositories as repo

        repo.write_audit(
            self.db,
            action_type="approval.created",
            payload_summary=f"{type}: {title}",
        )
        return self._orm_row(row.id)

    def auto_approve_if_eligible(
        self, approval, business_dna: Optional[BusinessDNA]
    ) -> bool:
        record = self._record_from_orm(approval)
        ok = self._core.auto_approve_if_eligible(record, business_dna)
        return ok

    def execute_approved_action(self, approval, actor: str = "desktop") -> Dict[str, Any]:
        record = self._record_from_orm(approval)
        if record.type == ApprovalType.GENERATE_REPORT.value:
            result = self._execute_generate_report(record.payload)
        elif record.type == ApprovalType.RESEARCH_LEAD.value:
            result = self._execute_research_lead(record.payload)
        elif record.type in ("KANBAN_TASK_COMPLETE", "KANBAN_TASK_STALLED"):
            from app.services import kanban_service as ksvc

            result = ksvc.finalize_kanban_approval(record.payload, board=record.payload.get("board"))
        else:
            exec_result = self._core.execute(record.id, actor=actor)
            return {
                "success": exec_result.success,
                "detail": exec_result.detail,
                "error": exec_result.error,
            }

        if result.get("success", True):
            self._core.store.update(
                record.id,
                status=ApprovalStatus.EXECUTED.value,
                resolved_by=actor,
                note="Executed successfully",
            )
            log_action(
                "approval.execute",
                actor=actor,
                payload_summary=record.title,
                approval_id=record.id,
                profile_id=record.profile_id,
            )
            try:
                from services.provenance.provenance_hooks import hook_approval_resolved

                hook_approval_resolved(
                    approval,
                    verdict="approved",
                    editor=actor,
                    profile_id=record.profile_id or "default",
                )
            except Exception:
                pass
        return result

    def get_core(self) -> CoreApprovalService:
        return self._core

    def _execute_generate_report(self, payload: dict) -> Dict[str, Any]:
        from app.services.reports_service import ReportsService

        profile_id = payload.get("profile_id")
        if not profile_id:
            return {"success": False, "error": "profile_id required"}
        report = ReportsService(self.db).generate_weekly(profile_id)
        return {"success": True, "detail": {"report_id": report.id}}

    def _execute_research_lead(self, payload: dict) -> Dict[str, Any]:
        from app.services.leads_service import LeadsService

        profile_id = payload.get("profile_id")
        if not profile_id:
            return {"success": False, "error": "profile_id required"}
        return {"success": True, "detail": LeadsService(self.db).run_icp_research(profile_id)}

    def _orm_row(self, approval_id: str):
        from app.db.repositories import get_approval

        return get_approval(self.db, approval_id)

    def _record_from_orm(self, approval) -> ApprovalRecord:
        try:
            payload = json.loads(approval.payload or "{}")
        except json.JSONDecodeError:
            payload = {}
        return ApprovalRecord(
            id=approval.id,
            type=approval.type,
            title=approval.title,
            description=approval.description or "",
            status=approval.status,
            payload=payload,
            profile_id=approval.profile_id,
            risk_level=getattr(approval, "risk_level", "MEDIUM"),
            created_at=approval.created_at,
            resolved_at=approval.resolved_at,
            resolved_by=approval.resolved_by,
            note=approval.note,
        )
