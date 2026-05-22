"""Hyper-personalised cold email drafting via Luminara Brain."""

from __future__ import annotations

import json
import logging
from typing import Optional

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.gap_scoring import compute_dna_lead_gaps, gaps_to_prompt_block
from services.lead_gen.models import EmailDraft, LeadCandidate
from services.lead_gen.outreach_roles import merge_outreach_context
from services.lead_gen.prompts import (
    COLD_EMAIL_PROMPT,
    OBLITERATUS_COPYWRITER_FRAGMENT,
    QWEN_MARKETING_STYLE,
)
from services.lead_gen.deep_research import enrich_deep_signals
from services.lead_gen.research_web import (
    crawl_website_signals,
    detect_ads_signal,
    enrich_gmb_signals,
)

logger = logging.getLogger(__name__)

# Fixture GMB hints keyed by business name substring
_GMB_FIXTURES = {
    "dental": {"review_count": 214, "rating": 4.8, "last_post_days": 45},
    "legal": {"review_count": 89, "rating": 4.6, "last_post_days": 120},
    "hvac": {"review_count": 156, "rating": 4.7, "last_post_days": 30},
    "coastal": {"review_count": 412, "rating": 4.5, "last_post_days": 14},
    "accounting": {"review_count": 34, "rating": 4.9, "last_post_days": 200},
}


class ColdEmailPersonaliser:
    def __init__(self, brain: LuminaraBrainClient | None = None) -> None:
        self.brain = brain or LuminaraBrainClient()

    def draft_outreach(
        self,
        lead: LeadCandidate,
        business_dna: BusinessDNA,
        *,
        outreach_goal: Optional[str] = None,
        outreach_role_id: Optional[str] = None,
        example_messages: Optional[list] = None,
        extra_context: Optional[str] = None,
    ) -> EmailDraft:
        research = self._personalisation_research(lead)
        gap_report = compute_dna_lead_gaps(lead, business_dna, research)
        outreach = merge_outreach_context(
            role_id=outreach_role_id,
            goal=outreach_goal,
            example_messages=example_messages,
        )
        examples_block = "\n".join(f"- {m}" for m in outreach.get("example_messages") or []) or "(none)"
        if extra_context:
            examples_block += f"\n\nAdditional context:\n{extra_context}"
        prompt = COLD_EMAIL_PROMPT.format(
            outreach_goal=outreach.get("goal") or "Book a short discovery call.",
            outreach_role=(
                f"{outreach.get('role_name') or 'B2B'} — {outreach.get('tone_hint') or QWEN_MARKETING_STYLE}"
            ),
            example_messages=examples_block,
            gap_analysis=gaps_to_prompt_block(gap_report),
            research_json=json.dumps(research.to_dict(), indent=2),
            dna_json=json.dumps(
                {
                    "business_name": business_dna.identity.business_name,
                    "voice": business_dna.brand_voice.model_dump(),
                    "services": business_dna.services.model_dump(),
                    "icp_pains": business_dna.icp.pain_points,
                },
                indent=2,
            ),
            lead_json=json.dumps(
                {
                    "business_name": lead.business_name,
                    "website": lead.website,
                    "location": lead.location,
                    "industry": lead.industry,
                    "fit_reasoning": lead.fit_reasoning,
                    "triggers": lead.trigger_events,
                    "gap_scores": gap_report,
                },
                indent=2,
            ),
            variant_angle="Balanced first-touch — use the strongest hook from research.",
            QWEN_STYLE=QWEN_MARKETING_STYLE,
        )

        try:
            data = self.brain.complete_json(prompt)
            draft = self._draft_from_brain(data, research, prompt)
        except Exception as exc:
            logger.warning("Brain email draft failed, using template: %s", exc)
            draft = self._template_draft(lead, business_dna, research, prompt)

        return draft

    def _personalisation_research(self, lead: LeadCandidate):
        research = crawl_website_signals(lead.website)
        gmb = None
        name_lower = lead.business_name.lower()
        for key, vals in _GMB_FIXTURES.items():
            if key in name_lower:
                gmb = vals
                break
        if gmb:
            enrich_gmb_signals(
                research,
                review_count=gmb.get("review_count"),
                rating=gmb.get("rating"),
                last_post_days=gmb.get("last_post_days"),
            )
        ads = detect_ads_signal(
            lead.website,
            running_ads=lead.raw_signals.get("running_google_ads"),
        )
        if ads is False and "No visible Google Ads" in str(lead.trigger_events):
            research.running_google_ads = False
            if not research.striking_gap:
                research.striking_gap = (
                    "No Google Ads visible — competitors may be capturing branded search."
                )
        elif ads is True:
            research.running_google_ads = True
        return enrich_deep_signals(research, lead)

    def _draft_from_brain(
        self, data: dict, research, prompt: str
    ) -> EmailDraft:
        subjects = data.get("subject_variants") or ["Quick question", "Idea for you", "Noticed something"]
        body = data.get("body_markdown") or "\n\n".join(
            filter(
                None,
                [
                    data.get("opening_line"),
                    data.get("problem_connection"),
                    data.get("value_proposition"),
                    data.get("social_proof"),
                    data.get("cta"),
                ],
            )
        )
        return EmailDraft(
            subject_variants=subjects[:3],
            opening_line=data.get("opening_line", ""),
            problem_connection=data.get("problem_connection", ""),
            value_proposition=data.get("value_proposition", ""),
            social_proof=data.get("social_proof", ""),
            cta=data.get("cta", "Worth a 15-minute call this week?"),
            ps_line=data.get("ps_line"),
            body_markdown=body,
            hook_observation=data.get("hook_observation", research.striking_gap),
            research=research,
            prompt_used=f"{OBLITERATUS_COPYWRITER_FRAGMENT}\n{prompt}",
        )

    def _template_draft(
        self, lead: LeadCandidate, dna: BusinessDNA, research, prompt: str
    ) -> EmailDraft:
        hook = research.striking_gap or (
            f"I noticed {lead.business_name}'s presence in {lead.location}."
        )
        if research.gmb_rating and research.gmb_review_count:
            hook = (
                f"I noticed your Google review score is {research.gmb_rating} "
                f"with {research.gmb_review_count} reviews — impressive social proof."
            )
        sender = dna.identity.business_name
        body = (
            f"{hook}\n\n"
            f"Many {lead.industry} businesses in {lead.location} struggle with "
            f"{dna.icp.pain_points[0] if dna.icp.pain_points else 'predictable lead flow'}.\n\n"
            f"We help owners get qualified conversations without generic blast outreach.\n\n"
            f"Worth a 15-minute call this week?\n\n— {sender}"
        )
        return EmailDraft(
            subject_variants=[
                f"Quick thought on {lead.business_name}",
                f"{lead.location} — one idea",
                "Saw something on your site",
            ],
            opening_line=hook,
            problem_connection="Connecting their situation to a pain you solve.",
            value_proposition="Qualified conversations, not volume.",
            social_proof=f"{sender} works with similar businesses in the region.",
            cta="Worth a 15-minute call this week?",
            ps_line="P.S. Happy to share one quick win even if we don't work together.",
            body_markdown=body,
            hook_observation=hook,
            research=research,
            prompt_used=f"{OBLITERATUS_COPYWRITER_FRAGMENT}\n{prompt}",
        )
