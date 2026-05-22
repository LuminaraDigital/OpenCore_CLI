"""DNA ↔ lead gap analysis for personalised outreach (no extra LLM call)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.models import LeadCandidate


def compute_dna_lead_gaps(
    lead: LeadCandidate,
    dna: BusinessDNA,
    research: Optional[Any] = None,
) -> Dict[str, Any]:
    """Return structured gaps and a 0–10 composite for prompt injection."""
    pains = list(dna.icp.pain_points or [])
    services = list(dna.services.core_services or []) if dna.services else []
    primary_pain = pains[0] if pains else "predictable lead flow"

    gaps: List[Dict[str, Any]] = []
    scores: Dict[str, float] = {}

    # Services / offer fit
    industry = (lead.industry or "").lower()
    if industry and pains:
        gaps.append(
            {
                "type": "icp_pain",
                "label": "ICP pain alignment",
                "detail": f"Lead in {lead.industry}; sender solves: {primary_pain}",
                "score": 8.0,
            }
        )
        scores["icp_pain"] = 8.0

    # Google Ads gap
    running_ads = getattr(research, "running_google_ads", None) if research else None
    if running_ads is False:
        gaps.append(
            {
                "type": "ads_gap",
                "label": "No visible Google Ads",
                "detail": "Competitors may capture branded search while they rely on organic/GMB.",
                "score": 7.5,
            }
        )
        scores["ads_gap"] = 7.5
    elif running_ads is True:
        gaps.append(
            {
                "type": "ads_active",
                "label": "Running Google Ads",
                "detail": "Optimise waste and landing-page conversion instead of cold-start ads.",
                "score": 5.0,
            }
        )
        scores["ads_gap"] = 5.0

    # Reviews / GMB
    rating = getattr(research, "gmb_rating", None) if research else None
    reviews = getattr(research, "gmb_review_count", None) if research else None
    if rating and reviews:
        if float(rating) >= 4.5 and int(reviews) >= 50:
            gaps.append(
                {
                    "type": "reviews_strength",
                    "label": "Strong reviews underused",
                    "detail": f"{rating}★ from {reviews} reviews — site may not convert that trust.",
                    "score": 7.0,
                }
            )
            scores["reviews"] = 7.0
        elif float(rating) < 4.0:
            gaps.append(
                {
                    "type": "reviews_weak",
                    "label": "Review reputation gap",
                    "detail": f"Rating {rating} — reputation recovery or generation angle.",
                    "score": 8.0,
                }
            )
            scores["reviews"] = 8.0

    # Website / striking gap from research
    striking = getattr(research, "striking_gap", None) if research else None
    if striking:
        gaps.append(
            {
                "type": "research_hook",
                "label": "Observed gap",
                "detail": str(striking)[:300],
                "score": 9.0,
            }
        )
        scores["hook"] = 9.0

    # Fit score from pipeline
    if lead.fit_score >= 7:
        scores["fit"] = float(lead.fit_score)
        gaps.append(
            {
                "type": "fit",
                "label": "High ICP fit",
                "detail": lead.fit_reasoning or f"Fit score {lead.fit_score}/10",
                "score": float(lead.fit_score),
            }
        )

    composite = round(sum(scores.values()) / len(scores), 1) if scores else 6.0

    return {
        "composite_gap_score": composite,
        "gaps": gaps,
        "primary_pain": primary_pain,
        "sender_services": services[:5],
        "recommended_angle": gaps[0]["label"] if gaps else "General outreach",
    }


def gaps_to_prompt_block(gap_report: Dict[str, Any]) -> str:
    lines = [
        f"Composite opportunity score: {gap_report.get('composite_gap_score')}/10",
        f"Recommended angle: {gap_report.get('recommended_angle')}",
        f"Primary pain to reference: {gap_report.get('primary_pain')}",
    ]
    for g in gap_report.get("gaps") or []:
        lines.append(f"- {g.get('label')}: {g.get('detail')}")
    return "\n".join(lines)
