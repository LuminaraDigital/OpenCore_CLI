"""Read/write structured lead metadata stored in ``research_notes`` JSON."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Literal, Optional

EngagementEventType = Literal["open", "click", "reply", "bounce", "unsubscribe", "sent"]
SuppressionReason = Literal["bounce", "unsubscribe", "manual", "complaint"]


def parse_lead_meta(research_notes: Optional[str]) -> Dict[str, Any]:
    if not research_notes:
        return {}
    try:
        data = json.loads(research_notes)
    except json.JSONDecodeError:
        return {"notes": research_notes}
    return data if isinstance(data, dict) else {}


def dump_lead_meta(meta: Dict[str, Any]) -> str:
    return json.dumps(meta, ensure_ascii=False)


def get_engagement(meta: Dict[str, Any]) -> Dict[str, Any]:
    return meta.setdefault(
        "engagement",
        {"events": [], "step_1_opened": False, "step_1_clicked": False, "warm_branch": False},
    )


def get_suppression(meta: Dict[str, Any]) -> Dict[str, Any]:
    return meta.setdefault("suppression", {"active": True, "reason": None, "at": None})


def is_suppressed(meta: Dict[str, Any]) -> bool:
    sup = meta.get("suppression") or {}
    return not sup.get("active", True)


def record_engagement(
    meta: Dict[str, Any],
    *,
    step_index: int,
    event_type: EngagementEventType,
) -> Dict[str, Any]:
    eng = get_engagement(meta)
    eng["events"].append({"step": step_index, "type": event_type})
    if step_index == 1 and event_type == "open":
        eng["step_1_opened"] = True
        eng["warm_branch"] = True
    if step_index == 1 and event_type == "click":
        eng["step_1_clicked"] = True
        eng["warm_branch"] = True
    if event_type in ("bounce", "unsubscribe"):
        sup = get_suppression(meta)
        sup["active"] = False
        sup["reason"] = event_type
        from datetime import datetime, timezone

        sup["at"] = datetime.now(timezone.utc).isoformat()
    if event_type == "reply":
        from services.lead_gen.reply_stop import cancel_followups_on_reply

        cancel_followups_on_reply(meta)
    return meta


def apply_suppression(meta: Dict[str, Any], reason: SuppressionReason) -> Dict[str, Any]:
    from datetime import datetime, timezone

    sup = get_suppression(meta)
    sup["active"] = False
    sup["reason"] = reason
    sup["at"] = datetime.now(timezone.utc).isoformat()
    return meta


def get_campaign(meta: Dict[str, Any]) -> Optional[str]:
    return meta.get("campaign_id")


def set_campaign(meta: Dict[str, Any], campaign_id: str, industry: str = "") -> Dict[str, Any]:
    meta["campaign_id"] = campaign_id
    if industry:
        meta["industry"] = industry
    return meta


def get_ab_assignment(meta: Dict[str, Any]) -> Optional[str]:
    ab = meta.get("ab_test") or {}
    return ab.get("variant")


def set_ab_assignment(meta: Dict[str, Any], test_id: str, variant: str) -> Dict[str, Any]:
    meta["ab_test"] = {"test_id": test_id, "variant": variant}
    return meta


def set_outreach_context(
    meta: Dict[str, Any],
    *,
    goal: Optional[str] = None,
    role_id: Optional[str] = None,
    example_messages: Optional[List[str]] = None,
) -> Dict[str, Any]:
    ctx = meta.setdefault("outreach", {})
    if goal is not None:
        ctx["goal"] = goal
    if role_id is not None:
        ctx["role_id"] = role_id
    if example_messages is not None:
        ctx["example_messages"] = example_messages
    return meta


def get_outreach_context(meta: Dict[str, Any]) -> Dict[str, Any]:
    return dict(meta.get("outreach") or {})
