"""Ghost membership revenue metrics, churn, and Telegram summaries."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx

from hermes_constants import get_hermes_home

from services.ghost_cms.client import GhostCmsClient, GhostCmsError
from services.ghost_cms.memory_log import append_ghost_revenue_line

SNAPSHOT_PATH = lambda: get_hermes_home() / "ghost_revenue_snapshots.jsonl"


def _cents_to_aud(cents: float) -> float:
    return round(float(cents) / 100.0, 2)


def _active_sub_amount_cents(sub: Dict[str, Any]) -> int:
    status = (sub.get("status") or "").lower()
    if status not in ("active", "trialing"):
        return 0
    for key in ("amount", "monthly_amount", "price"):
        raw = sub.get(key)
        if raw is not None:
            try:
                return int(raw)
            except (TypeError, ValueError):
                pass
    plan = sub.get("plan") or sub.get("tier") or {}
    if isinstance(plan, dict):
        for key in ("amount", "monthly_price", "price"):
            raw = plan.get(key)
            if raw is not None:
                try:
                    return int(raw)
                except (TypeError, ValueError):
                    pass
    return 0


def _member_paid_info(member: Dict[str, Any]) -> Tuple[bool, int, str]:
    """Return (is_paid, monthly_cents, tier_label)."""
    subs = member.get("subscriptions") or member.get("products") or []
    if not isinstance(subs, list):
        subs = []
    total = 0
    labels: List[str] = []
    for sub in subs:
        if not isinstance(sub, dict):
            continue
        amt = _active_sub_amount_cents(sub)
        if amt > 0:
            total += amt
            tier_raw = sub.get("tier") or sub.get("plan") or {}
            if isinstance(tier_raw, dict):
                labels.append(str(tier_raw.get("name") or tier_raw.get("nickname") or "paid"))
            else:
                labels.append(str(tier_raw or "paid"))
    if total > 0:
        return True, total, labels[0] if labels else "paid"
    status = (member.get("status") or "").lower()
    if status in ("paid", "comped"):
        return True, 0, status
    return False, 0, "free"


def fetch_all_members(client: Optional[GhostCmsClient] = None) -> List[Dict[str, Any]]:
    cli = client or GhostCmsClient()
    members: List[Dict[str, Any]] = []
    page = 1
    while page <= 50:
        data = cli.list_members(limit=100, page=page)
        batch = data.get("members") or []
        if not batch:
            break
        members.extend([m for m in batch if isinstance(m, dict)])
        meta = data.get("meta") or {}
        pagination = meta.get("pagination") or {}
        if page >= int(pagination.get("pages") or 1):
            break
        page += 1
    return members


def compute_revenue_metrics(
    members: Optional[List[Dict[str, Any]]] = None,
    *,
    client: Optional[GhostCmsClient] = None,
) -> Dict[str, Any]:
    """MRR, paid/free counts, tier breakdown from Ghost members."""
    rows = members if members is not None else fetch_all_members(client)
    free_count = 0
    paid_count = 0
    mrr_cents = 0
    by_tier: Dict[str, int] = {}
    paid_emails: Set[str] = set()

    for m in rows:
        email = (m.get("email") or "").strip().lower()
        paid, cents, label = _member_paid_info(m)
        if paid:
            paid_count += 1
            mrr_cents += cents
            by_tier[label] = by_tier.get(label, 0) + 1
            if email:
                paid_emails.add(email)
        else:
            free_count += 1

    return {
        "at": datetime.now(timezone.utc).isoformat(),
        "total_members": len(rows),
        "free_members": free_count,
        "paid_members": paid_count,
        "mrr_cents": mrr_cents,
        "mrr_aud": _cents_to_aud(mrr_cents),
        "arr_aud": round(_cents_to_aud(mrr_cents) * 12, 2),
        "paid_by_tier": by_tier,
        "paid_member_emails": sorted(paid_emails),
    }


def _load_snapshots(max_lines: int = 90) -> List[Dict[str, Any]]:
    path = SNAPSHOT_PATH()
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()[-max_lines:]
    out: List[Dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def append_snapshot(metrics: Dict[str, Any]) -> None:
    path = SNAPSHOT_PATH()
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "at": metrics.get("at") or datetime.now(timezone.utc).isoformat(),
        "paid_members": metrics.get("paid_members", 0),
        "free_members": metrics.get("free_members", 0),
        "mrr_aud": metrics.get("mrr_aud", 0),
        "paid_emails": metrics.get("paid_member_emails") or [],
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def compute_churn(metrics: Dict[str, Any], *, days: int = 7) -> Dict[str, Any]:
    """Compare current paid set to snapshot from ~7 days ago."""
    snapshots = _load_snapshots()
    if not snapshots:
        return {"churned_7d": 0, "new_paid_7d": 0, "note": "no_history"}
    current = set(metrics.get("paid_member_emails") or [])
    # pick oldest snapshot in window (first line) vs latest before current
    if len(snapshots) < 2:
        prior_emails: Set[str] = set()
    else:
        prior = snapshots[-2] if len(snapshots) >= 2 else snapshots[0]
        prior_emails = set(prior.get("paid_emails") or [])
    churned = prior_emails - current
    new_paid = current - prior_emails
    return {
        "churned_7d": len(churned),
        "churned_emails": sorted(churned)[:20],
        "new_paid_7d": len(new_paid),
        "new_paid_emails": sorted(new_paid)[:20],
        "days": days,
    }


def format_weekly_telegram_report(
    metrics: Dict[str, Any],
    churn: Dict[str, Any],
) -> str:
    lines = [
        "📊 *Luminara Knowledge Hub — weekly revenue*",
        "",
        f"Members: {metrics.get('total_members', 0)} "
        f"(free {metrics.get('free_members', 0)} · paid {metrics.get('paid_members', 0)})",
        f"MRR: *${metrics.get('mrr_aud', 0):,.2f} AUD* · ARR ~${metrics.get('arr_aud', 0):,.0f}",
        f"New paid (7d): {churn.get('new_paid_7d', 0)} · Churned (7d): {churn.get('churned_7d', 0)}",
    ]
    by_tier = metrics.get("paid_by_tier") or {}
    if by_tier:
        tier_bits = ", ".join(f"{k}: {v}" for k, v in sorted(by_tier.items()))
        lines.append(f"Tiers: {tier_bits}")
    lines.append("")
    lines.append("_Ghost + Stripe · auto-report from OpenCore_")
    return "\n".join(lines)


def append_revenue_memory_line(line: str) -> None:
    append_ghost_revenue_line(line)


def send_telegram_message(text: str, *, parse_mode: str = "Markdown") -> Dict[str, Any]:
    from services.ghost_cms.telegram_notify import send_telegram_message as _send

    return _send(text, parse_mode=parse_mode)


def run_weekly_revenue_report(
    *,
    send_telegram: bool = True,
    write_memory: bool = True,
) -> Dict[str, Any]:
    metrics = compute_revenue_metrics()
    append_snapshot(metrics)
    churn = compute_churn(metrics)
    report_text = format_weekly_telegram_report(metrics, churn)

    if write_memory:
        append_revenue_memory_line(
            f"Weekly MRR ${metrics.get('mrr_aud', 0):,.2f} AUD — "
            f"paid {metrics.get('paid_members', 0)} — "
            f"new {churn.get('new_paid_7d', 0)} / churn {churn.get('churned_7d', 0)}"
        )

    telegram_result = {"sent": False}
    if send_telegram:
        telegram_result = send_telegram_message(report_text)

    return {
        "metrics": metrics,
        "churn": churn,
        "report": report_text,
        "telegram": telegram_result,
    }
