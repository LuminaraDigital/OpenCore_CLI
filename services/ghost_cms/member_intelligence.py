"""Ghost member webhooks → MEMORY.md, audience leads, employee follow-ups."""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from hermes_constants import get_hermes_home

from services.ghost_cms.memory_log import append_ghost_member_line
from services.ghost_cms.telegram_notify import notify_member_event

logger = logging.getLogger(__name__)

QUEUE_PATH = lambda: get_hermes_home() / "ghost_member_actions.jsonl"
GHOST_MEMBERS_JSONL = lambda: get_hermes_home() / "memory" / "ghost_members.jsonl"


def _default_profile_id() -> str:
    raw = os.environ.get("LUMINARA_GHOST_PROFILE_ID", "").strip()
    if raw:
        return raw
    try:
        from services import business_dna_service as dna_svc

        profiles = dna_svc.list_profiles() or []
        if profiles:
            return profiles[0].profile_id
    except Exception:
        pass
    return "default"


def _parse_member(payload: Dict[str, Any]) -> Dict[str, Any]:
    block = payload.get("member") or {}
    current = block.get("current") or block.get("previous") or {}
    previous = block.get("previous") or {}
    email = (current.get("email") or "").strip().lower()
    name = (current.get("name") or email.split("@")[0] or "Subscriber").strip()
    subs = current.get("subscriptions") or []
    paid = False
    tier_label = "free"
    mrr = 0.0
    for sub in subs if isinstance(subs, list) else []:
        if not isinstance(sub, dict):
            continue
        status = (sub.get("status") or "").lower()
        if status in ("active", "trialing"):
            paid = True
            tier_raw = sub.get("tier") or sub.get("plan")
            if isinstance(tier_raw, dict):
                tier_label = str(tier_raw.get("name") or tier_raw.get("nickname") or "paid")
            else:
                tier_label = str(tier_raw or "paid")
            try:
                mrr += float(sub.get("amount") or sub.get("monthly_amount") or 0) / 100.0
            except (TypeError, ValueError):
                pass
    return {
        "id": current.get("id"),
        "email": email,
        "name": name,
        "tier": "paid" if paid else "free",
        "tier_label": str(tier_label) if paid else "free",
        "mrr_delta": mrr,
        "subscriptions": subs,
        "previous": previous,
        "labels": current.get("labels") or [],
    }


def _parse_post(payload: Dict[str, Any]) -> Dict[str, Any]:
    post = (payload.get("post") or {}).get("current") or payload.get("post") or {}
    return {
        "id": post.get("id"),
        "title": post.get("title") or "",
        "slug": post.get("slug") or "",
        "url": post.get("url") or post.get("permalink") or "",
        "status": post.get("status"),
    }


def _append_jsonl(path: Path, row: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def enqueue_action(action: str, payload: Dict[str, Any]) -> None:
    row = {
        "at": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "payload": payload,
        "status": "pending",
    }
    _append_jsonl(QUEUE_PATH(), row)




def _delegate_async(employee: str, task: str) -> None:
    def _run() -> None:
        try:
            from agent.employees import EmployeeManager

            EmployeeManager().delegate_to(employee, task)
        except Exception as exc:
            logger.warning("Ghost follow-up delegate failed (%s): %s", employee, exc)

    threading.Thread(target=_run, daemon=True, name=f"ghost-{employee}").start()


def queue_member_followups(member: Dict[str, Any], *, event: str, post_slug: str = "") -> None:
    email = member.get("email") or ""
    name = member.get("name") or email
    tier = member.get("tier") or "free"
    enqueue_action(
        "delegate_followups",
        {"member": member, "event": event, "post_slug": post_slug},
    )
    if os.environ.get("GHOST_WEBHOOK_SYNC_DELEGATE", "1").strip().lower() in (
        "1",
        "true",
        "yes",
    ):
        task_sales = (
            f"New Ghost newsletter member ({event}): {name} <{email}> — tier {tier}. "
            f"Draft a short personalised welcome follow-up for Luminara Digital. "
            f"Reference AU/SEA SME growth. Do not send without approval."
        )
        task_lead = (
            f"Ghost audience lead {email} ({tier}) needs CRM nurture. "
            f"Log recommended sequence steps and whether to add to cold outreach pipeline."
        )
        _delegate_async("sales-coach", task_sales)
        _delegate_async("lead-gen-specialist", task_lead)


def process_member_added(
    payload: Dict[str, Any],
    *,
    lead_hook: Optional[Any] = None,
) -> Dict[str, Any]:
    member = _parse_member(payload)
    if not member.get("email"):
        return {"status": "ignored", "reason": "missing_email"}

    post_slug = (payload.get("post") or {}).get("slug") or ""
    line = (
        f"New {member['tier']} member: {member['email']}"
        + (f" ({member['name']})" if member.get("name") else "")
        + (f" — joined via {post_slug}" if post_slug else "")
    )
    append_ghost_member_line(line)
    _append_jsonl(
        GHOST_MEMBERS_JSONL(),
        {"event": "member.added", "member": member, "at": datetime.now(timezone.utc).isoformat()},
    )

    lead_info = {}
    if lead_hook:
        try:
            lead_info = lead_hook(
                member=member,
                event="member.added",
                post_slug=post_slug,
                profile_id=_default_profile_id(),
            )
        except Exception as exc:
            logger.warning("Ghost lead upsert failed (member.added): %s", exc)
            lead_info = {"error": str(exc)}

    queue_member_followups(member, event="member.added", post_slug=post_slug)
    telegram = notify_member_event(
        member, event="member.added", post_slug=post_slug, converted=False
    )
    return {"status": "ok", "member": member, "lead": lead_info, "telegram": telegram}


def process_member_updated(
    payload: Dict[str, Any],
    *,
    lead_hook: Optional[Any] = None,
) -> Dict[str, Any]:
    member = _parse_member(payload)
    prev = member.get("previous") or {}
    prev_paid = bool(prev.get("subscriptions"))
    now_paid = member.get("tier") == "paid"
    converted = now_paid and not prev_paid

    if converted:
        mrr = member.get("mrr_delta") or 0
        line = (
            f"Paid conversion: {member['email']} — tier {member.get('tier_label')} "
            + (f"— MRR +${mrr:.0f}" if mrr else "")
        )
    else:
        line = f"Member updated: {member['email']} — tier {member.get('tier')}"
    append_ghost_member_line(line)
    _append_jsonl(
        GHOST_MEMBERS_JSONL(),
        {
            "event": "member.updated",
            "member": member,
            "converted": converted,
            "at": datetime.now(timezone.utc).isoformat(),
        },
    )

    lead_info = {}
    if lead_hook and member.get("email"):
        try:
            lead_info = lead_hook(
                member=member,
                event="member.updated",
                profile_id=_default_profile_id(),
            )
        except Exception as exc:
            logger.warning("Ghost lead upsert failed (member.updated): %s", exc)
            lead_info = {"error": str(exc)}

    telegram = {"sent": False}
    if converted:
        queue_member_followups(member, event="paid_conversion")
        task = (
            f"Ghost member upgraded to paid: {member['name']} <{member['email']}>. "
            "Draft a thank-you + onboarding email and suggest upsell to agency services."
        )
        _delegate_async("sales-coach", task)
        telegram = notify_member_event(member, event="paid_conversion", converted=True)

    return {
        "status": "ok",
        "member": member,
        "converted": converted,
        "lead": lead_info,
        "telegram": telegram,
    }


def process_post_published(payload: Dict[str, Any]) -> Dict[str, Any]:
    post = _parse_post(payload)
    slug = post.get("slug") or ""
    title = post.get("title") or "Untitled"
    line = f"Published post: {title}" + (f" — /{slug}" if slug else "")
    append_ghost_member_line(line)
    _append_jsonl(
        GHOST_MEMBERS_JSONL(),
        {"event": "post.published", "post": post, "at": datetime.now(timezone.utc).isoformat()},
    )
    if os.environ.get("GHOST_NOTIFY_POST_PUBLISHED", "").strip().lower() in ("1", "true"):
        _delegate_async(
            "marketing-manager",
            f"Ghost post published: {title}. Summarise for Telegram and note cross-promo opportunities.",
        )
    return {"status": "ok", "post": post}


def process_pending_queue(max_items: int = 5) -> Dict[str, int]:
    """Drain pending jsonl actions (cron safety net)."""
    path = QUEUE_PATH()
    if not path.is_file():
        return {"processed": 0}
    lines = path.read_text(encoding="utf-8").splitlines()
    pending = []
    done = []
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("status") == "pending":
            pending.append(row)
        else:
            done.append(line)
    processed = 0
    for row in pending[:max_items]:
        row["status"] = "processed"
        processed += 1
        done.append(json.dumps(row, ensure_ascii=False))
    for row in pending[max_items:]:
        done.append(json.dumps(row, ensure_ascii=False))
    path.write_text("\n".join(done) + ("\n" if done else ""), encoding="utf-8")
    return {"processed": processed, "remaining": max(0, len(pending) - processed)}
