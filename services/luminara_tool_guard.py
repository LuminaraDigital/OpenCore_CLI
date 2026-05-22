"""Dangerous copilot / outreach actions that require UI confirmation."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional


_RE_BULK_SEQ = re.compile(
    r"\bapply\s+(?:(\w+)\s+)?(?:(?:warm\s+)?sequence|campaign)\s+"
    r"(?:to\s+)?(?:(\d+)\s+)?leads?\b",
    re.I,
)
_RE_LAUNCH = re.compile(
    r"\b(?:launch|start|run)\s+outreach\b|\bbulk\s+(?:send|email|outreach)\b",
    re.I,
)
_RE_QUEUE_FU = re.compile(
    r"\b(?:queue|process|run)\s+(?:due\s+)?follow[- ]?ups?\b",
    re.I,
)
_RE_BULK_APPROVE = re.compile(r"\b(?:bulk|approve)\s+(?:all\s+)?(?:emails?|drafts?|leads?)\b", re.I)


@dataclass
class GuardedAction:
    kind: str
    title: str
    description: str
    profile_id: str = "default"


def tool_guard_enabled() -> bool:
    return os.environ.get("LUMINARA_TOOL_GUARD", "1").lower() not in (
        "0",
        "false",
        "no",
    )


def classify_user_message(text: str, *, profile_id: str = "default") -> Optional[GuardedAction]:
    """Return a guarded action descriptor if confirmation is required."""
    if not tool_guard_enabled():
        return None
    t = (text or "").strip()
    if not t:
        return None

    m = _RE_BULK_SEQ.search(t)
    if m:
        raw_t = (m.group(1) or "legal").lower()
        count = m.group(2) or "multiple"
        return GuardedAction(
            kind="bulk_apply_sequence",
            title=f"Apply {raw_t} sequence to {count} leads",
            description="Updates sequence templates and follow-up schedule on matched leads.",
            profile_id=profile_id,
        )

    if _RE_LAUNCH.search(t):
        return GuardedAction(
            kind="launch_outreach",
            title="Launch outreach batch",
            description="May queue emails and create approvals for sending.",
            profile_id=profile_id,
        )

    if _RE_QUEUE_FU.search(t):
        return GuardedAction(
            kind="queue_followups",
            title="Queue due follow-ups",
            description="Creates approval rows for day-3+ sequence steps in your send window.",
            profile_id=profile_id,
        )

    if _RE_BULK_APPROVE.search(t):
        return GuardedAction(
            kind="bulk_approve_emails",
            title="Bulk approve outreach emails",
            description="Approves multiple pending email drafts at once.",
            profile_id=profile_id,
        )

    return None


HERMES_TOOL_NAMES_REQUIRING_CONFIRM = frozenset(
    {
        "launch_outreach",
        "send_bulk_emails",
        "bulk_apply_sequence",
    }
)


def hermes_tool_requires_confirm(tool_name: str) -> bool:
    if not tool_guard_enabled():
        return False
    return (tool_name or "").lower() in HERMES_TOOL_NAMES_REQUIRING_CONFIRM
