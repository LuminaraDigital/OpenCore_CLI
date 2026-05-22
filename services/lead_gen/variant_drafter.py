"""Three A/B email variants per lead via Luminara Brain (OBLITERATUS prompts)."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.email_personaliser import ColdEmailPersonaliser
from services.lead_gen.gap_scoring import compute_dna_lead_gaps, gaps_to_prompt_block
from services.lead_gen.models import EmailDraft, LeadCandidate
from services.lead_gen.outreach_roles import merge_outreach_context
from services.lead_gen.prompts import (
    COLD_EMAIL_PROMPT,
    QWEN_MARKETING_STYLE,
    VARIANT_ANGLES,
)

logger = logging.getLogger(__name__)


class VariantEmailDrafter:
    def __init__(
        self,
        brain: Optional[LuminaraBrainClient] = None,
        personaliser: Optional[ColdEmailPersonaliser] = None,
    ) -> None:
        self.brain = brain or LuminaraBrainClient()
        self.personaliser = personaliser or ColdEmailPersonaliser(brain=self.brain)

    def draft_variants(
        self,
        lead: LeadCandidate,
        business_dna: BusinessDNA,
        *,
        variants: int = 3,
        outreach_goal: Optional[str] = None,
        outreach_role_id: Optional[str] = None,
        example_messages: Optional[list] = None,
        extra_context: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        research = self.personaliser._personalisation_research(lead)
        gap_report = compute_dna_lead_gaps(lead, business_dna, research)
        outreach = merge_outreach_context(
            role_id=outreach_role_id,
            goal=outreach_goal,
            example_messages=example_messages,
        )
        examples_block = "\n".join(f"- {m}" for m in outreach.get("example_messages") or []) or "(none)"
        if extra_context:
            examples_block += f"\n\nAdditional context:\n{extra_context}"

        angles = list(VARIANT_ANGLES.keys())[:variants]
        out: List[Dict[str, Any]] = []

        for angle in angles:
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
                    },
                    indent=2,
                ),
                variant_angle=VARIANT_ANGLES[angle],
                QWEN_STYLE=QWEN_MARKETING_STYLE,
            )
            try:
                data = self.brain.complete_json(prompt, temperature=0.55)
                draft = self.personaliser._draft_from_brain(data, research, prompt)
            except Exception as exc:
                logger.warning("Variant %s failed, using template: %s", angle, exc)
                draft = self.personaliser._template_draft(
                    lead, business_dna, research, prompt
                )
            out.append(
                {
                    "angle": angle,
                    "label": angle.replace("_", " ").title(),
                    "subject_variants": draft.subject_variants,
                    "hook_observation": draft.hook_observation,
                    "body_markdown": draft.body_markdown,
                    "cta": draft.cta,
                    "social_proof": draft.social_proof,
                    "markdown": draft.to_markdown(),
                }
            )
        return out
