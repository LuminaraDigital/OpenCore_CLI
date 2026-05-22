"""Deterministic mock swarm outputs for CI and offline dev."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

from services.lead_gen.models import EmailDraft, LeadCandidate
from services.marketing_intelligence.models import WeeklyReport
from services.swarms.models import EmailEnsembleResult, MarketingStrategy


def _mock_email(angle: str, company: str, flagship_offer: str) -> EmailDraft:
    bodies = {
        "pain-point": (
            f"Hi — I noticed {company} may be leaving leads on the table. "
            f"We help similar businesses with {flagship_offer}. Worth a 10-min chat?"
        ),
        "opportunity": (
            f"Hi — there's clear upside for {company} in your market. "
            f"Our {flagship_offer} typically lifts qualified pipeline in 60 days."
        ),
        "social-proof": (
            f"Hi — peers near {company} improved reply rates after we applied "
            f"{flagship_offer}. Happy to share one relevant case study."
        ),
    }
    body = bodies.get(angle, bodies["opportunity"])
    return EmailDraft(
        subject_variants=[f"{angle.title()} — {company}"],
        opening_line=f"Hi — quick note for {company}.",
        problem_connection="Growth may be capped by discoverability.",
        value_proposition=flagship_offer,
        social_proof="Similar AU SMBs saw measurable pipeline lift.",
        cta="Open to a 10-minute call this week?",
        body_markdown=body,
        hook_observation=f"Angle: {angle}",
        prompt_used=f"mock/{angle}",
    )


def mock_weekly_report(profile_id: str, connector_data: dict) -> WeeklyReport:
    keys = ", ".join(connector_data.keys()) or "none"
    return WeeklyReport(
        profile_id=profile_id,
        week_ending=date.today(),
        markdown=(
            "## Weekly Intelligence (mock)\n\n"
            "Parallel analysis from analytics, ads, and SEO specialists.\n\n"
            f"- Connector keys: {keys}\n"
            "- Mock: CPA improved 12% WoW\n"
            "- Mock: Organic clicks +8%\n"
            "- Risk: Ad spend pacing 15% over plan\n"
        ),
        findings=[],
        actions=[],
        anomalies=[],
        drafts=[],
    )


def mock_email_ensemble(lead: LeadCandidate, flagship_offer: str) -> EmailEnsembleResult:
    company = lead.business_name or "your business"
    labels = ["pain-point", "opportunity", "social-proof"]
    variants = [_mock_email(l, company, flagship_offer) for l in labels]
    selected = variants[1]
    return EmailEnsembleResult(
        variants=variants,
        selected=selected,
        aggregator_reasoning=(
            "Selected the opportunity-led variant: it balances specificity with "
            "a measurable outcome and avoids sounding alarmist on first touch."
        ),
        variant_labels=labels,
    )


def mock_lead_pipeline(businesses: List[str]) -> List[LeadCandidate]:
    out = []
    for i, name in enumerate(businesses):
        slug = name.lower().replace(" ", "")
        out.append(
            LeadCandidate(
                business_name=name,
                website=f"https://{slug}.example",
                location="Melbourne VIC",
                industry="Local services",
                fit_score=max(5.0, 9.0 - i * 0.5),
                fit_reasoning=f"Mock research for {name}",
            )
        )
    return out


def mock_strategy(objective: str) -> MarketingStrategy:
    return MarketingStrategy(
        objective=objective,
        markdown=(
            f"# Marketing Strategy (mock)\n\n**Objective:** {objective}\n\n"
            "## SEO\nExpand topical clusters.\n\n"
            "## Paid\nShift 20% to retargeting.\n\n"
            "## Content\nTwo case studies per month.\n"
        ),
        channel_plans={
            "seo": "Topical authority + technical fixes",
            "ads": "ROAS-first budget split",
            "content": "Case-study led nurture",
            "lead_gen": "ICP: AU SMB services",
        },
        raw=objective,
    )


def mock_router_output(task: str) -> Dict[str, Any]:
    t = task.lower()
    if "email" in t or "cold" in t:
        wtype = "mixture_of_agents"
    elif "strategy" in t or "q3" in t or "quarter" in t:
        wtype = "hierarchical"
    elif "analyse" in t or "analyze" in t or "performance" in t or "week" in t:
        wtype = "concurrent"
    elif "find" in t or "business" in t or "lead" in t:
        wtype = "sequential"
    else:
        wtype = "concurrent"
    return {"workflow_type": wtype, "task": task, "rationale": f"Routed to {wtype} (mock)"}
