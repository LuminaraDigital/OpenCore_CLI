"""Expected runtime budgets per marketing task type."""

from __future__ import annotations

import re
from typing import Optional

# Seconds — marketing-manager sets these in task bodies via task_type metadata
DEFAULT_EXPECTED_SECONDS = 3600
HEARTBEAT_INTERVAL_SECONDS = 300

EXPECTED_BY_HINT: dict[str, int] = {
    "weekly_intel": 7200,
    "weekly": 7200,
    "intelligence": 7200,
    "lead_research": 3600,
    "lead_gen": 3600,
    "icp": 3600,
    "email_draft": 1800,
    "outreach": 1800,
    "seo_audit": 5400,
    "content_calendar": 3600,
    "ads_optim": 3600,
    "onboarding": 7200,
    "monthly_report": 5400,
    "synthesis": 2400,
    "scoring": 1200,
}


def infer_task_type(title: str, body: Optional[str] = None) -> str:
    text = f"{title} {body or ''}".lower()
    if "weekly intelligence" in text or "synthesis" in text:
        return "weekly_intel"
    if "ga4" in text or "analytics" in text:
        return "weekly_intel"
    if "icp" in text or "lead research" in text:
        return "lead_research"
    if "email" in text or "outreach" in text:
        return "email_draft"
    if "seo" in text or "search console" in text:
        return "seo_audit"
    if "ads" in text or "campaign" in text:
        return "ads_optim"
    if "onboard" in text:
        return "onboarding"
    if "monthly report" in text:
        return "monthly_report"
    if "content calendar" in text:
        return "content_calendar"
    if "score" in text and "lead" in text:
        return "scoring"
    return "default"


def expected_duration_seconds(
    title: str,
    body: Optional[str] = None,
    *,
    task_type: Optional[str] = None,
) -> int:
    if task_type and task_type in EXPECTED_BY_HINT:
        return EXPECTED_BY_HINT[task_type]
    m = re.search(r"expected_duration:\s*(\d+)\s*(m|min|h|hr|hours?)?", body or "", re.I)
    if m:
        n = int(m.group(1))
        unit = (m.group(2) or "m").lower()
        if unit.startswith("h"):
            return n * 3600
        return n * 60
    hint = infer_task_type(title, body)
    return EXPECTED_BY_HINT.get(hint, DEFAULT_EXPECTED_SECONDS)
