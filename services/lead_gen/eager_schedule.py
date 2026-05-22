"""Pre-compute full send timeline before activate (cold-cli eager schedule)."""

from __future__ import annotations

import os
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from zoneinfo import ZoneInfo

from services.lead_gen.send_window import in_send_window, is_send_day, next_send_slot


def _gap_seconds() -> int:
    lo = int(os.environ.get("LUMINARA_SEND_GAP_MIN", "90"))
    hi = int(os.environ.get("LUMINARA_SEND_GAP_MAX", "140"))
    return random.randint(lo, hi)


def _lead_tz(meta: Dict[str, Any], default_tz: str) -> str:
    return str(meta.get("schedule_timezone") or meta.get("timezone") or default_tz)


def build_eager_schedule(
    sequence: List[Dict[str, Any]],
    *,
    meta: Optional[Dict[str, Any]] = None,
    campaign: Optional[Dict[str, Any]] = None,
    start_at: Optional[datetime] = None,
    default_tz: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Attach ``send_at`` ISO timestamps to each step, respecting send_days and windows.
    """
    meta = meta or {}
    campaign = campaign or {}
    tz_name = _lead_tz(meta, default_tz or os.environ.get("LUMINARA_SEND_TZ", "Australia/Melbourne"))
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("UTC")

    send_days = campaign.get("send_days") or meta.get("send_days")
    window_start = campaign.get("send_window_start") or os.environ.get(
        "LUMINARA_SEND_WINDOW_START", "09:00"
    )
    window_end = campaign.get("send_window_end") or os.environ.get(
        "LUMINARA_SEND_WINDOW_END", "17:00"
    )

    cursor = start_at
    if cursor is None:
        cursor = datetime.now(tz)
    elif cursor.tzinfo is None:
        cursor = cursor.replace(tzinfo=tz)
    else:
        cursor = cursor.astimezone(tz)

    if not in_send_window(cursor, start=window_start, end=window_end, tz_name=tz_name):
        cursor = next_send_slot(
            cursor,
            send_days=send_days,
            start=window_start,
            end=window_end,
            tz_name=tz_name,
        )
    elif send_days and not is_send_day(cursor, send_days=send_days):
        cursor = next_send_slot(
            cursor,
            send_days=send_days,
            start=window_start,
            end=window_end,
            tz_name=tz_name,
        )

    out: List[Dict[str, Any]] = []
    for step in sequence:
        idx = int(step.get("sequence_index") or step.get("step") or len(out) + 1)
        day_offset = int(step.get("day_offset") or 0)
        if day_offset > 0 and out:
            cursor = cursor + timedelta(days=day_offset)
            if send_days and not is_send_day(cursor, send_days=send_days):
                cursor = next_send_slot(
                    cursor,
                    send_days=send_days,
                    start=window_start,
                    end=window_end,
                    tz_name=tz_name,
                )
        if not in_send_window(cursor, start=window_start, end=window_end, tz_name=tz_name):
            cursor = next_send_slot(
                cursor,
                send_days=send_days,
                start=window_start,
                end=window_end,
                tz_name=tz_name,
            )
        entry = dict(step)
        entry["sequence_index"] = idx
        entry["send_at"] = cursor.astimezone(timezone.utc).isoformat()
        entry["send_at_local"] = cursor.isoformat()
        entry["timezone"] = tz_name
        out.append(entry)
        cursor = cursor + timedelta(seconds=_gap_seconds())

    return out


def campaign_preview(
    leads: List[Dict[str, Any]],
    sequence: List[Dict[str, Any]],
    *,
    campaign: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Summarize eager schedule across leads (first N detailed)."""
    campaign = campaign or {}
    previews: List[Dict[str, Any]] = []
    total_steps = 0
    for lead in leads[:20]:
        meta = lead.get("meta") or {}
        sched = build_eager_schedule(sequence, meta=meta, campaign=campaign)
        total_steps += len(sched)
        previews.append(
            {
                "lead_id": lead.get("id"),
                "business_name": lead.get("business_name"),
                "steps": [
                    {
                        "index": s.get("sequence_index"),
                        "send_at": s.get("send_at"),
                        "subject": (s.get("subject") or "")[:80],
                    }
                    for s in sched
                ],
            }
        )
    return {
        "lead_count": len(leads),
        "preview_count": len(previews),
        "total_scheduled_steps": total_steps,
        "previews": previews,
        "campaign": campaign,
    }
