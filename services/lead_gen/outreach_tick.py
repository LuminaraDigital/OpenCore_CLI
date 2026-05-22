"""Unified outreach tick — due follow-ups, blacklist, send window, Gmail replies."""

from __future__ import annotations

import os
from typing import Any, Callable, Dict


def run_outreach_tick(
    *,
    profile_id: str,
    process_followups_fn: Callable[[str], Dict[str, Any]],
    list_leads_fn: Callable[[str], Any],
    apply_gmail_reply_fn: Callable[[str], Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Single tick: Gmail replies → window check → blacklist stats → queue follow-ups.
    """
    from services.lead_gen.blacklist import list_blacklist
    from services.lead_gen.send_window import in_send_window

    bl = list_blacklist()
    result: Dict[str, Any] = {
        "profile_id": profile_id,
        "blacklist": {
            "emails": len(bl.get("emails") or []),
            "domains": len(bl.get("domains") or []),
        },
        "in_send_window": in_send_window(),
    }

    gmail_result: Dict[str, Any] = {"skipped": "disabled"}
    if os.environ.get("LUMINARA_GMAIL_REPLY_WATCH", "1").lower() not in (
        "0",
        "false",
        "no",
    ):
        try:
            from services.lead_gen.gmail_reply_watcher import poll_gmail_replies

            gmail_result = poll_gmail_replies(
                profile_id,
                apply_reply_fn=lambda lead_id, **_: apply_gmail_reply_fn(lead_id),
                list_leads_fn=list_leads_fn,
            )
        except Exception as exc:
            gmail_result = {"ok": False, "error": str(exc)}
    result["gmail_replies"] = gmail_result

    if not result["in_send_window"]:
        result["followups"] = {
            "queued": 0,
            "skipped": "outside_send_window",
        }
        return result

    leads = list_leads_fn(profile_id)
    blocked = 0
    for lead in leads:
        from services.lead_gen.blacklist import is_blacklisted
        from services.lead_gen.lead_metadata import parse_lead_meta

        meta = parse_lead_meta(getattr(lead, "research_notes", None) or "")
        email = meta.get("email") or ""
        if is_blacklisted(email=email):
            blocked += 1
    result["blacklisted_leads"] = blocked

    result["followups"] = process_followups_fn(profile_id)
    return result
