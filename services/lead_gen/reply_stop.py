"""Reply-stop — remove lead from sequence when they reply (openoutreach / coldjot pattern)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

_EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+)$")


def _domain(email: str) -> Optional[str]:
    m = _EMAIL_RE.match((email or "").strip().lower())
    return m.group(1) if m else None


def cancel_followups_on_domain_reply(
    all_meta: List[Dict[str, Any]],
    *,
    reply_email: str,
) -> int:
    """Stop all leads on the same domain when stop_on_domain_reply is enabled (cold-cli)."""
    dom = _domain(reply_email)
    if not dom:
        return 0
    count = 0
    for meta in all_meta:
        if not meta.get("stop_on_domain_reply"):
            continue
        lead_dom = _domain(str(meta.get("email") or ""))
        if lead_dom == dom and not meta.get("sequence_stopped"):
            cancel_followups_on_reply(meta)
            meta["sequence_stopped_reason"] = "domain_reply"
            count += 1
    return count


def cancel_followups_on_reply(meta: Dict[str, Any]) -> Dict[str, Any]:
    """Mark pending/queued follow-ups cancelled; freeze sequence."""
    now = datetime.now(timezone.utc).isoformat()
    for item in meta.get("followup_schedule") or []:
        if item.get("status") in ("pending", "queued"):
            item["status"] = "cancelled"
            item["cancelled_reason"] = "reply"
    meta["sequence_stopped"] = True
    meta["sequence_stopped_reason"] = "reply"
    meta["sequence_stopped_at"] = now
    eng = meta.setdefault("engagement", {})
    eng["replied_at"] = now
    return meta
