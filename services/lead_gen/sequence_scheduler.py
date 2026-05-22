"""Schedule sequence follow-ups (day 3+) with approval gates."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def schedule_sequence_followups(
    meta: Dict[str, Any],
    sequence: List[Dict[str, Any]],
    *,
    from_status: str = "sent",
) -> Dict[str, Any]:
    """
    Attach ``followup_schedule`` to lead meta for steps with day_offset >= 3.

    Each entry: step_index, due_at ISO, subject/body snapshot, status pending|queued|done.
    """
    if from_status != "sent":
        return meta
    schedule: List[Dict[str, Any]] = []
    base = _now()
    for step in sequence:
        idx = int(step.get("sequence_index") or step.get("step") or 0)
        if idx <= 1:
            continue
        day = int(step.get("day_offset") or 3)
        if day < 3:
            continue
        due = base + timedelta(days=day)
        schedule.append(
            {
                "step_index": idx,
                "day_offset": day,
                "due_at": due.isoformat(),
                "subject": step.get("subject", ""),
                "body_preview": (step.get("body") or "")[:400],
                "status": "pending",
                "approval_id": None,
            }
        )
    meta["followup_schedule"] = schedule
    meta["followup_schedule_updated_at"] = base.isoformat()
    return meta


def due_followups(meta: Dict[str, Any], *, grace_hours: int = 0) -> List[Dict[str, Any]]:
    """Return pending follow-ups that are due (or within grace window)."""
    items = list(meta.get("followup_schedule") or [])
    out: List[Dict[str, Any]] = []
    now = _now()
    for item in items:
        if item.get("status") != "pending":
            continue
        raw = item.get("due_at")
        if not raw:
            continue
        try:
            due = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if due <= now + timedelta(hours=grace_hours):
            out.append(item)
    return out


def mark_followup_queued(meta: Dict[str, Any], step_index: int, approval_id: str) -> Dict[str, Any]:
    for item in meta.get("followup_schedule") or []:
        if int(item.get("step_index", 0)) == step_index:
            item["status"] = "queued"
            item["approval_id"] = approval_id
    return meta


def mark_followup_done(meta: Dict[str, Any], step_index: int) -> Dict[str, Any]:
    for item in meta.get("followup_schedule") or []:
        if int(item.get("step_index", 0)) == step_index:
            item["status"] = "done"
    return meta


def campaign_performance_summary(
    leads_meta: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Aggregate campaign/sequence stats for copilot reporting."""
    by_campaign: Dict[str, Dict[str, int]] = {}
    templates: Dict[str, int] = {}
    suppressed = 0
    warm = 0
    for meta in leads_meta:
        cid = meta.get("campaign_id") or "unassigned"
        bucket = by_campaign.setdefault(
            cid,
            {"leads": 0, "opened": 0, "warm": 0, "suppressed": 0},
        )
        bucket["leads"] += 1
        eng = meta.get("engagement") or {}
        if eng.get("step_1_opened"):
            bucket["opened"] += 1
        if eng.get("warm_branch"):
            warm += 1
            bucket["warm"] += 1
        sup = meta.get("suppression") or {}
        if sup.get("active") is False:
            suppressed += 1
            bucket["suppressed"] += 1
        tid = meta.get("sequence_template_id")
        if tid:
            templates[tid] = templates.get(tid, 0) + 1
    sent = 0
    replies = 0
    positive_replies = 0
    for meta in leads_meta:
        for ev in (meta.get("engagement") or {}).get("events") or []:
            et = ev.get("type")
            if et == "sent":
                sent += 1
            if et == "reply":
                replies += 1
                positive_replies += 1

    positive_reply_rate = round(positive_replies / sent, 4) if sent else 0.0

    return {
        "by_campaign": by_campaign,
        "templates": templates,
        "total_warm": warm,
        "total_suppressed": suppressed,
        "emails_sent_events": sent,
        "replies": replies,
        "positive_replies": positive_replies,
        "positive_reply_rate": positive_reply_rate,
    }
