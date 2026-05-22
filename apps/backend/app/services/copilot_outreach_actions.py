"""Deterministic copilot actions for outreach (no main-agent cache break)."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

_TEMPLATE_ALIASES = {
    "legal": "legal",
    "law": "legal",
    "trades": "trades",
    "hvac": "trades",
    "dental": "dental",
    "health": "dental",
    "ecommerce": "ecommerce",
    "e-commerce": "ecommerce",
    "hospitality": "hospitality",
    "hotel": "hospitality",
}

_RE_APPLY_SEQ = re.compile(
    r"\bapply\s+(?:(\w+)\s+)?(?:(?:warm\s+)?sequence|campaign)\s+"
    r"(?:to\s+)?(?:(\d+)\s+)?leads?\b",
    re.I,
)
_RE_SEGMENT = re.compile(
    r"\b(?:segment|filter|show)\s+leads?\b|\bleads?\s+(?:in|with|where)\b",
    re.I,
)
_RE_CAMPAIGN = re.compile(
    r"\b(?:campaign\s+performance|explain\s+campaigns?|sequence\s+stats?|"
    r"email\s+campaign\s+analytics)\b",
    re.I,
)
_RE_FOLLOWUP = re.compile(
    r"\b(?:queue|process|run)\s+(?:due\s+)?follow[- ]?ups?\b",
    re.I,
)
_RE_SEND_LOG = re.compile(r"\b(?:send\s+log|outreach\s+log|emails?\s+sent)\b", re.I)
_RE_SPAM_CHECK = re.compile(
    r"\b(?:spam\s+check|deliverability\s+check|check\s+(?:this\s+)?draft)\b",
    re.I,
)
_RE_QUALITY = re.compile(
    r"\b(?:list\s+quality|quality\s+scorecard|grade\s+(?:my\s+)?leads)\b",
    re.I,
)
_RE_DOMAIN_DOCTOR = re.compile(
    r"\b(?:domain\s+doctor|check\s+(?:my\s+)?(?:sending\s+)?domain|spf|dkim|dmarc|mx\s+check)\b",
    re.I,
)
_RE_PREVIEW = re.compile(
    r"\b(?:preview\s+(?:campaign|schedule)|campaign\s+preview|eager\s+schedule)\b",
    re.I,
)
_RE_TICK = re.compile(r"\b(?:outreach\s+tick|run\s+tick)\b", re.I)
_RE_BLACKLIST = re.compile(r"\b(?:blacklist|do\s+not\s+contact)\b", re.I)
_RE_URL = re.compile(r"https?://[^\s\])>\"']+", re.I)
_RE_INTAKE = re.compile(
    r"\b(?:add|intake|import|save)\s+(?:this\s+)?(?:lead|business|prospect)\b|"
    r"\b(?:research|study|analyse|analyze)\s+(?:this\s+)?(?:business|company|website)\b|"
    r"https?://",
    re.I,
)
_RE_BATCH_FIND = re.compile(
    r"\b(?:find|discover|research)\s+(\d+)?\s*(?:new\s+)?(?:leads?|business(?:es)?|prospects?)\b",
    re.I,
)
_RE_VARIANTS = re.compile(
    r"\b(?:3\s+)?(?:a/?b\s+)?(?:email\s+)?variants?\b|"
    r"\bwrite\s+three\s+(?:subject|email)\b",
    re.I,
)
_RE_DRAFT_LEAD = re.compile(
    r"\b(?:draft|write)\s+(?:outreach|cold\s+email|email)\s+(?:for|to)\b",
    re.I,
)


def plan_outreach_action(
    user_message: str,
    *,
    profile_id: str = "default",
    db_session=None,
) -> Optional[Dict[str, Any]]:
    """Build an executable plan without running it (for confirmation guard)."""
    if db_session is None:
        return None
    text = (user_message or "").strip()
    if not text:
        return None
    from app.services.leads_service import LeadsService

    svc = LeadsService(db_session)

    m = _RE_APPLY_SEQ.search(text)
    if m:
        raw_t = (m.group(1) or "legal").lower()
        template_id = _TEMPLATE_ALIASES.get(raw_t, raw_t)
        count = int(m.group(2)) if m.group(2) else 12
        seg = svc.segment_leads(
            profile_id,
            industry=template_id if template_id in _TEMPLATE_ALIASES.values() else None,
            min_fit=6.0,
            exclude_suppressed=True,
        )
        ids = [row["id"] for row in seg.get("leads", [])][:count]
        if not ids:
            seg = svc.segment_leads(profile_id, min_fit=5.0)
            ids = [row["id"] for row in seg.get("leads", [])][:count]
        return {
            "kind": "bulk_apply_sequence",
            "profile_id": profile_id,
            "template_id": template_id,
            "lead_ids": ids,
            "max_leads": count,
        }

    if _RE_CAMPAIGN.search(text):
        return {"kind": "campaign_analytics", "profile_id": profile_id}

    if _RE_SEGMENT.search(text):
        industry = None
        for key in _TEMPLATE_ALIASES:
            if re.search(rf"\b{key}\b", text, re.I):
                industry = _TEMPLATE_ALIASES[key]
                break
        warm = bool(re.search(r"\bwarm\b", text, re.I))
        return {
            "kind": "segment_leads",
            "profile_id": profile_id,
            "industry": industry,
            "warm_only": warm,
        }

    if _RE_FOLLOWUP.search(text):
        return {"kind": "queue_followups", "profile_id": profile_id}

    if _RE_SEND_LOG.search(text):
        return {"kind": "send_log", "profile_id": profile_id}

    if _RE_SPAM_CHECK.search(text):
        return {"kind": "spam_check_lead", "profile_id": profile_id}

    if _RE_QUALITY.search(text):
        return {"kind": "quality_scorecard", "profile_id": profile_id}

    if _RE_DOMAIN_DOCTOR.search(text):
        email_m = re.search(r"[\w.+-]+@[\w.-]+\.\w+", text)
        return {
            "kind": "domain_doctor",
            "profile_id": profile_id,
            "email": email_m.group(0) if email_m else "",
        }

    if _RE_PREVIEW.search(text):
        tmpl_m = re.search(
            r"\b(legal|trades|dental|ecommerce|hospitality|hvac|law)\b", text, re.I
        )
        template_id = _TEMPLATE_ALIASES.get(
            (tmpl_m.group(1).lower() if tmpl_m else "legal"), "legal"
        )
        return {
            "kind": "campaign_preview",
            "profile_id": profile_id,
            "template_id": template_id,
        }

    if _RE_TICK.search(text):
        return {"kind": "outreach_tick", "profile_id": profile_id}

    if _RE_BLACKLIST.search(text):
        return {"kind": "blacklist_status", "profile_id": profile_id}

    if _RE_INTAKE.search(text) or _RE_URL.search(text):
        from services.lead_gen.intake import extract_url

        url = extract_url(text)
        name_m = re.search(
            r"(?:business|company|called|named)\s+[\"']?([A-Za-z0-9][A-Za-z0-9\s&'.-]{2,60})",
            text,
            re.I,
        )
        loc_m = re.search(
            r"\b(?:in|near|around)\s+([A-Za-z]+(?:\s+[A-Za-z]+)?(?:\s+VIC)?)\b", text, re.I
        )
        return {
            "kind": "intake_business",
            "profile_id": profile_id,
            "website": url,
            "business_name": (name_m.group(1).strip() if name_m else ""),
            "location": (loc_m.group(1).strip() if loc_m else ""),
            "auto_draft": bool(_RE_DRAFT_LEAD.search(text) or "draft" in text.lower()),
        }

    m_find = _RE_BATCH_FIND.search(text)
    if m_find:
        count = int(m_find.group(1)) if m_find.group(1) else 10
        return {
            "kind": "batch_research",
            "profile_id": profile_id,
            "batch_size": min(30, max(3, count)),
        }

    if _RE_VARIANTS.search(text):
        lead_m = re.search(
            r"\bfor\s+([A-Za-z0-9][A-Za-z0-9\s&'.-]{2,50})(?:\s*$|\s+with)",
            text,
            re.I,
        )
        return {
            "kind": "draft_variants",
            "profile_id": profile_id,
            "business_name_hint": lead_m.group(1).strip() if lead_m else "",
        }

    return None


def execute_outreach_plan(plan: Dict[str, Any], *, db_session) -> str:
    """Run a plan produced by plan_outreach_action."""
    from app.services.leads_service import LeadsService

    svc = LeadsService(db_session)
    kind = plan.get("kind")
    profile_id = plan.get("profile_id", "default")

    if kind == "bulk_apply_sequence":
        result = svc.bulk_apply_sequence_template(
            profile_id,
            plan["template_id"],
            plan.get("lead_ids"),
            max_leads=int(plan.get("max_leads") or 50),
        )
        try:
            from services.luminara_reflection import reflect_campaign_run

            stats = svc.campaign_analytics(profile_id)
            reflect_campaign_run(profile_id, stats, trigger="bulk_apply_sequence")
        except Exception:
            pass
        return (
            f"### Applied **{plan['template_id']}** sequence\n"
            f"- Leads updated: **{result.get('applied', 0)}**\n"
            f"- Template: `{plan['template_id']}`\n"
            + (
                "\n".join(f"- ⚠ {e}" for e in (result.get("errors") or [])[:5])
                if result.get("errors")
                else ""
            )
            + "\n\n_Lesson saved to memory._ Open **Leads → Campaigns** to review."
        )

    if kind == "campaign_analytics":
        stats = svc.campaign_analytics(profile_id)
        try:
            from services.luminara_reflection import reflect_campaign_run

            reflected = reflect_campaign_run(profile_id, stats, trigger="campaign_analytics")
            mem_note = reflected.get("summary", "")[:200]
        except Exception:
            mem_note = ""
        lines = [
            "### Campaign & sequence performance",
            f"Leads on profile: **{stats.get('lead_count', 0)}**",
            f"Warm branch: **{stats.get('total_warm', 0)}** · Suppressed: **{stats.get('total_suppressed', 0)}**",
            "",
            "**By campaign**",
        ]
        for cid, bucket in (stats.get("by_campaign") or {}).items():
            lines.append(
                f"- `{cid}`: {bucket.get('leads', 0)} leads, "
                f"{bucket.get('opened', 0)} opened step 1, {bucket.get('warm', 0)} warm"
            )
        if stats.get("templates"):
            lines.append("\n**Templates in use**")
            for tid, n in stats["templates"].items():
                lines.append(f"- {tid}: {n} leads")
        rate = stats.get("positive_reply_rate")
        if rate is not None and stats.get("emails_sent_events"):
            lines.append(
                f"\n**Positive reply rate:** {float(rate) * 100:.1f}% "
                f"({stats.get('positive_replies', 0)} replies / {stats.get('emails_sent_events', 0)} sends)"
            )
        if mem_note:
            lines.append(f"\n**Memory** — {mem_note}")
        return "\n".join(lines)

    if kind == "segment_leads":
        seg = svc.segment_leads(
            profile_id,
            industry=plan.get("industry"),
            min_fit=6.0,
            warm_only=bool(plan.get("warm_only")),
        )
        lines = [f"### Segment — **{seg.get('count', 0)}** leads", ""]
        for row in (seg.get("leads") or [])[:15]:
            lines.append(
                f"- **{row.get('business_name')}** · fit {row.get('fit_score')} · "
                f"{row.get('industry') or '—'} · {row.get('status')}"
            )
        if seg.get("count", 0) > 15:
            lines.append(f"\n_…and {seg['count'] - 15} more._")
        return "\n".join(lines)

    if kind == "queue_followups":
        result = svc.process_due_followups(profile_id)
        n = result.get("queued", 0)
        return (
            f"### Follow-up queue\n"
            f"Created **{n}** approval(s) for due sequence steps (day 3+).\n"
            "Review them in **Approvals** before send."
        )

    if kind == "spam_check_lead":
        from app.db import repositories as repo

        leads = repo.list_leads(db_session, profile_id=profile_id)
        drafted = [l for l in leads if l.email_draft][:1]
        if not drafted:
            return "No drafted leads to check — run **AI draft** on a lead first."
        from services.lead_gen.spam_checker import check_email_copy
        from services.lead_gen.lead_metadata import parse_lead_meta

        lead = drafted[0]
        meta = parse_lead_meta(lead.research_notes)
        subj = meta.get("draft_subject") or f"Idea for {lead.business_name}"
        report = check_email_copy(subj, lead.email_draft or "")
        lines = [
            f"### Deliverability — {lead.business_name}",
            f"**Score:** {report['score']}/100 (grade {report['grade']})",
            f"**Ready to send:** {'yes' if report['ready_to_send'] else 'fix issues first'}",
            "",
        ]
        for issue in report.get("issues") or []:
            lines.append(f"- {issue.get('hint')}")
        return "\n".join(lines)

    if kind == "quality_scorecard":
        card = svc.quality_scorecard(profile_id, min_fit=6.0)
        lines = [
            "### List quality scorecard",
            f"- Leads scored: **{card.get('count', 0)}**",
            f"- Bulk-ready: **{card.get('bulk_ready_count', 0)}**",
            f"- Average: **{card.get('average_score_pct', 0)}%**",
            f"- {card.get('recommendation', '')}",
            "",
        ]
        for row in (card.get("leads") or [])[:10]:
            lines.append(
                f"- **{row.get('business_name')}** — {row.get('grade')} ({row.get('score_pct')}%)"
            )
        return "\n".join(lines)

    if kind == "domain_doctor":
        email = (plan.get("email") or "").strip()
        if not email:
            return "Add your sender email (e.g. `you@yourdomain.com`) so I can run **domain doctor**."
        report = svc.check_sender_domain(email)
        checks = report.get("checks") or {}
        lines = [
            f"### Domain doctor — `{report.get('domain', '')}`",
            f"**Grade:** {report.get('grade', '?')}",
            f"- MX: {'✓' if checks.get('mx', {}).get('ok') else '✗'}",
            f"- SPF: {'✓' if checks.get('spf', {}).get('ok') else '✗'}",
            f"- DMARC: {'✓' if checks.get('dmarc', {}).get('ok') else '✗'}",
            f"- DKIM: {'✓' if checks.get('dkim', {}).get('ok') else '✗'} "
            f"({', '.join(checks.get('dkim', {}).get('selectors') or []) or 'none found'})",
        ]
        for rec in report.get("recommendations") or []:
            lines.append(f"- _{rec}_")
        return "\n".join(lines)

    if kind == "campaign_preview":
        prev = svc.campaign_schedule_preview(
            profile_id, plan.get("template_id", "legal"), max_leads=10
        )
        lines = [
            "### Campaign schedule preview",
            f"- Leads: **{prev.get('lead_count', 0)}** (showing {prev.get('preview_count', 0)})",
            f"- Total scheduled steps: **{prev.get('total_scheduled_steps', 0)}**",
            "",
        ]
        for p in (prev.get("previews") or [])[:5]:
            lines.append(f"**{p.get('business_name')}**")
            for step in (p.get("steps") or [])[:3]:
                lines.append(
                    f"  - Step {step.get('index')}: {step.get('send_at', '')[:16]} — "
                    f"{step.get('subject', '')[:50]}"
                )
        lines.append("\n_Activate with **apply sequence** when ready._")
        return "\n".join(lines)

    if kind == "outreach_tick":
        tick = svc.outreach_tick(profile_id)
        fu = tick.get("followups") or {}
        return (
            "### Outreach tick\n"
            f"- Send window open: **{tick.get('in_send_window')}**\n"
            f"- Blacklisted leads on profile: **{tick.get('blacklisted_leads', 0)}**\n"
            f"- Follow-ups queued: **{fu.get('queued', 0)}**\n"
            f"- Global blacklist: {tick.get('blacklist', {})}"
        )

    if kind == "blacklist_status":
        bl = svc.list_outreach_blacklist()
        return (
            "### Outreach blacklist\n"
            f"- Emails: **{len(bl.get('emails') or [])}**\n"
            f"- Domains: **{len(bl.get('domains') or [])}**\n"
            "_Add via API `POST /leads/blacklist` with email or domain._"
        )

    if kind == "intake_business":
        try:
            result = svc.intake_business(
                profile_id,
                website=plan.get("website") or "",
                business_name=plan.get("business_name") or "",
                location=plan.get("location") or "",
                auto_draft=bool(plan.get("auto_draft", True)),
            )
        except ValueError as exc:
            return f"Could not intake lead: {exc}"
        lines = [
            "### Lead intaked",
            f"- **{result.get('business_name')}** · fit **{result.get('fit_score')}**",
            f"- Website: {result.get('website')}",
            f"- Lead id: `{result.get('lead_id')}`",
        ]
        if result.get("fit_reasoning"):
            lines.append(f"- Hook: {result['fit_reasoning'][:200]}")
        if result.get("approval_id"):
            lines.append(
                f"- Draft ready — approval `{result['approval_id']}` (review in **Approvals**)"
            )
        elif result.get("draft"):
            lines.append("- Draft saved on lead (no approval yet).")
        lines.append("\n_Open **Leads** to edit or pick **3 A/B variants**._")
        return "\n".join(lines)

    if kind == "batch_research":
        job = svc.start_batch_research(
            profile_id, int(plan.get("batch_size") or 10)
        )
        return (
            "### Finding new leads\n"
            f"Research job **`{job.get('job_id')}`** started "
            f"(batch {plan.get('batch_size', 10)}).\n"
            "Ask me **research status** or open **Leads** in a minute."
        )

    if kind == "draft_variants":
        from app.db import repositories as repo

        hint = (plan.get("business_name_hint") or "").strip().lower()
        leads = repo.list_leads(db_session, profile_id=profile_id)
        target = None
        if hint:
            for lead in leads:
                if hint in (lead.business_name or "").lower():
                    target = lead
                    break
        if not target:
            drafted = [l for l in leads if l.email_draft or l.status == "drafted"]
            target = drafted[0] if drafted else (leads[0] if leads else None)
        if not target:
            return "No leads yet — say **find 10 leads in Melbourne** or paste a business URL to intake."
        res = svc.draft_variants_for_lead(target.id, variants=3)
        lines = [
            f"### 3 email variants — **{target.business_name}**",
            f"Lead `{target.id}` — pick one in **Leads** or tell me **use variant pain**.",
            "",
        ]
        for v in res.get("variants") or []:
            subs = ", ".join((v.get("subject_variants") or [])[:2])
            lines.append(f"**{v.get('label')}** — _{subs}_")
            lines.append(f"> {str(v.get('hook_observation') or '')[:120]}")
            lines.append("")
        return "\n".join(lines)

    if kind == "send_log":
        log = svc.get_send_log(profile_id=profile_id, limit=20)
        recs = log.get("records") or []
        if not recs:
            return "No sends logged yet. Approvals → send appends to your outreach log."
        lines = ["### Recent sends", ""]
        for r in recs[:12]:
            lines.append(
                f"- {r.get('at', '')[:16]} · **{r.get('to')}** · "
                f"{r.get('channel')} · {r.get('subject', '')[:40]}"
            )
        return "\n".join(lines)

    return "Unknown action plan."


def try_outreach_action(
    user_message: str,
    *,
    profile_id: str = "default",
    db_session=None,
) -> Optional[str]:
    """
    If the message matches an outreach command, run it and return markdown reply.
    Otherwise return None (caller continues with agent/preflight).
    """
    if db_session is None:
        return None
    text = (user_message or "").strip()
    if not text:
        return None

    from services.luminara_tool_guard import classify_user_message, tool_guard_enabled

    if tool_guard_enabled() and classify_user_message(text, profile_id=profile_id):
        return None

    plan = plan_outreach_action(text, profile_id=profile_id, db_session=db_session)
    if plan:
        return execute_outreach_plan(plan, db_session=db_session)
    return None
