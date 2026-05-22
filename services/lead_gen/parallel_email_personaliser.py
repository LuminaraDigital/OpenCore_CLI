"""Parallel cold-email drafting via Claw Code."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import List, Optional, Tuple

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.conversation_scorer import ConversationScorer
from services.lead_gen.email_personaliser import ColdEmailPersonaliser
from services.lead_gen.models import EmailDraft, LeadCandidate, Message
from services.runtimes.claw_runtime import ClawRuntime
from services.runtimes.claw_skill_adapter import port_bundled_luminara_skills

logger = logging.getLogger(__name__)

ANGLE_PROMPTS = {
    "pain": "Variant angle: pain-point — what is hurting their business right now.",
    "opportunity": "Variant angle: opportunity — what they are missing vs competitors.",
    "social_proof": "Variant angle: social proof — what similar businesses achieved.",
}


class ParallelEmailPersonaliser:
    def __init__(
        self,
        runtime: Optional[ClawRuntime] = None,
        scorer: Optional[ConversationScorer] = None,
    ) -> None:
        self.runtime = runtime or ClawRuntime()
        self.scorer = scorer or ConversationScorer()
        self._fallback = ColdEmailPersonaliser()

    def personalise_batch(
        self,
        leads: List[LeadCandidate],
        business_dna: BusinessDNA,
        variants: int = 3,
        model: str = "luminara-brain-fast",
    ) -> List[EmailDraft]:
        return asyncio.run(
            self.personalise_batch_async(leads, business_dna, variants, model)
        )

    async def personalise_batch_async(
        self,
        leads: List[LeadCandidate],
        business_dna: BusinessDNA,
        variants: int = 3,
        model: str = "luminara-brain-fast",
    ) -> List[EmailDraft]:
        port_bundled_luminara_skills()
        self.runtime.configure_ollama_endpoint()

        if not self.runtime.detect():
            return [self._fallback.draft_outreach(lead, business_dna) for lead in leads]

        best_drafts: List[EmailDraft] = []
        angles = list(ANGLE_PROMPTS.keys())[:variants]

        for lead in leads:
            prompts = [
                self._variant_prompt(lead, business_dna, angle) for angle in angles
            ]
            try:
                responses = await self.runtime.run_parallel(
                    prompts, model=model, max_workers=variants
                )
            except Exception as exc:
                logger.warning("claw email batch failed for %s: %s", lead.business_name, exc)
                best_drafts.append(self._fallback.draft_outreach(lead, business_dna))
                continue

            drafts = [self._parse_draft(r) for r in responses]
            best = self._select_best_draft(drafts, lead)
            best_drafts.append(best)

        return best_drafts

    def _variant_prompt(
        self, lead: LeadCandidate, dna: BusinessDNA, angle: str
    ) -> str:
        angle_line = ANGLE_PROMPTS[angle]
        return (
            f"Use skill luminara-cold-email. {angle_line} "
            f"Lead: {lead.business_name} ({lead.website}). "
            f"DNA voice: {dna.brand_voice.tone}. "
            "Return JSON: subject_variants, opening_line, problem_connection, "
            "value_proposition, social_proof, cta, body_markdown, hook_observation."
        )

    def _parse_draft(self, raw: str) -> EmailDraft:
        try:
            data = json.loads(raw) if raw.strip().startswith("{") else {}
            if not data:
                data = json.loads(self.runtime._parse_prompt_output(raw))
        except json.JSONDecodeError:
            data = {"body_markdown": raw}

        return EmailDraft(
            subject_variants=list(data.get("subject_variants", ["Follow up"])),
            opening_line=str(data.get("opening_line", "")),
            problem_connection=str(data.get("problem_connection", "")),
            value_proposition=str(data.get("value_proposition", "")),
            social_proof=str(data.get("social_proof", "")),
            cta=str(data.get("cta", "")),
            body_markdown=str(data.get("body_markdown", raw)),
            hook_observation=str(data.get("hook_observation", "")),
            ps_line=data.get("ps_line"),
            prompt_used="claw/luminara-cold-email",
        )

    def _select_best_draft(
        self, drafts: List[EmailDraft], lead: LeadCandidate
    ) -> EmailDraft:
        if len(drafts) == 1:
            return drafts[0]

        best = drafts[0]
        best_score = -1
        for draft in drafts:
            thread = [
                Message(role="rep", content=draft.body_markdown),
                Message(role="lead", content="Thanks, tell me more."),
            ]
            score = self.scorer.score_conversation(thread, lead)
            if score.probability_score > best_score:
                best_score = score.probability_score
                best = draft
        return best
