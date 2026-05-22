"""Approval execution registry."""

from __future__ import annotations

from typing import Any, Dict

from services.approval_models import ApprovalType, ExecutionResult
from services.executors.ads_executor import AdsExecutor
from services.executors.content_executor import ContentExecutor
from services.executors.email_executor import EmailExecutor


class ExecutorRegistry:
    def __init__(self) -> None:
        self._email = EmailExecutor()
        self._ads = AdsExecutor()
        self._content = ContentExecutor()

    def execute(self, approval_type: str, payload: Dict[str, Any]) -> ExecutionResult:
        if approval_type == ApprovalType.SEND_EMAIL.value:
            return self._email.send_single_email(
                to=payload.get("to", ""),
                subject=payload.get("subject", ""),
                body=payload.get("body", payload.get("draft", "")),
                from_name=payload.get("from_name"),
                reply_to=payload.get("reply_to"),
                lead_id=payload.get("lead_id"),
                profile_id=payload.get("profile_id"),
                approval_id=payload.get("approval_id"),
                sequence_step=payload.get("sequence_step"),
                email_template_id=payload.get("email_template_id"),
                draft_struct=payload.get("draft_struct"),
                business_name=payload.get("business_name", ""),
            )
        if approval_type == ApprovalType.SEND_BULK_EMAILS.value:
            return self._email.send_bulk_emails(payload.get("emails", []))
        if approval_type == ApprovalType.CHANGE_BUDGET.value:
            return self._ads.apply_budget_change(
                payload.get("campaign_id", ""),
                float(payload.get("new_budget", 0)),
                customer_id=payload.get("customer_id"),
            )
        if approval_type == ApprovalType.CHANGE_AD.value:
            return self._ads.apply_keyword_pause(
                payload.get("customer_id", ""),
                list(payload.get("keyword_ids", [])),
            )
        if approval_type == ApprovalType.PUBLISH_CONTENT.value:
            return self._content.publish(payload)
        if approval_type == ApprovalType.UPDATE_WEBSITE.value:
            return self._content.save_website_change(payload)
        if approval_type == ApprovalType.GENERATE_REPORT.value:
            return ExecutionResult(
                success=True,
                detail={"message": "Report generation delegated to backend", "payload": payload},
            )
        if approval_type == ApprovalType.RESEARCH_LEAD.value:
            return ExecutionResult(
                success=True,
                detail={"message": "ICP research delegated to backend", "payload": payload},
            )
        return ExecutionResult(success=False, error=f"No executor for type {approval_type}")


_registry: ExecutorRegistry | None = None


def get_executor_registry() -> ExecutorRegistry:
    global _registry
    if _registry is None:
        _registry = ExecutorRegistry()
    return _registry
