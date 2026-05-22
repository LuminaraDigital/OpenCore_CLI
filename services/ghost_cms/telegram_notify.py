"""Telegram notifications for Ghost CMS events."""

from __future__ import annotations

import os
from typing import Any, Dict

import httpx


def _telegram_chat_id() -> str:
    return (
        os.environ.get("LUMINARA_GHOST_MEMBER_TELEGRAM_CHAT_ID", "").strip()
        or os.environ.get("LUMINARA_GHOST_REVENUE_TELEGRAM_CHAT_ID", "").strip()
        or os.environ.get("LUMINARA_TELEGRAM_CHAT_ID", "").strip()
        or os.environ.get("TELEGRAM_HOME_CHANNEL", "").strip()
    )


def member_notify_enabled() -> bool:
    return os.environ.get("GHOST_MEMBER_NOTIFY_TELEGRAM", "1").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def send_telegram_message(text: str, *, parse_mode: str = "Markdown") -> Dict[str, Any]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = _telegram_chat_id()
    if not token or not chat_id:
        return {
            "sent": False,
            "error": "Set TELEGRAM_BOT_TOKEN and LUMINARA_GHOST_MEMBER_TELEGRAM_CHAT_ID (or LUMINARA_TELEGRAM_CHAT_ID)",
        }
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text[:4096], "parse_mode": parse_mode}
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json=payload)
        data = resp.json() if resp.content else {}
        if resp.status_code >= 400 or not data.get("ok"):
            return {"sent": False, "error": data.get("description") or resp.text[:300]}
        return {"sent": True, "message_id": (data.get("result") or {}).get("message_id")}
    except Exception as exc:
        return {"sent": False, "error": str(exc)}


def format_member_added_message(
    member: Dict[str, Any],
    *,
    event: str,
    post_slug: str = "",
) -> str:
    name = member.get("name") or member.get("email") or "Subscriber"
    email = member.get("email") or ""
    tier = member.get("tier") or "free"
    tier_label = member.get("tier_label") or tier
    lines = [
        "👋 *New Ghost member*",
        "",
        f"*{name}*",
        f"`{email}`",
        f"Tier: *{tier_label}* ({tier})",
    ]
    if post_slug:
        lines.append(f"Via post: `{post_slug}`")
    lines.append("")
    lines.append("_sales-coach follow-up queued in OpenCore_")
    return "\n".join(lines)


def format_member_conversion_message(member: Dict[str, Any]) -> str:
    name = member.get("name") or member.get("email") or "Member"
    email = member.get("email") or ""
    tier_label = member.get("tier_label") or "paid"
    mrr = member.get("mrr_delta") or 0
    lines = [
        "💳 *Ghost paid conversion*",
        "",
        f"*{name}* — `{email}`",
        f"Tier: *{tier_label}*",
    ]
    if mrr:
        lines.append(f"MRR +${mrr:,.0f} AUD (est.)")
    lines.append("")
    lines.append("_sales-coach onboarding draft queued_")
    return "\n".join(lines)


def notify_member_event(
    member: Dict[str, Any],
    *,
    event: str,
    post_slug: str = "",
    converted: bool = False,
) -> Dict[str, Any]:
    """Send instant Telegram ping for member webhooks (best-effort)."""
    if not member_notify_enabled():
        return {"sent": False, "skipped": "GHOST_MEMBER_NOTIFY_TELEGRAM=0"}
    if converted:
        text = format_member_conversion_message(member)
    else:
        text = format_member_added_message(member, event=event, post_slug=post_slug)
    return send_telegram_message(text)
