"""Adaptive follow-up email sequences."""

from __future__ import annotations

import json
import logging
from typing import List, Optional

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.sequence_engine import resolve_follow_up_plan
from services.lead_gen.models import ConversationScore, EmailDraft, FollowUpEmail, LeadCandidate
from services.lead_gen.prompts import FOLLOW_UP_PROMPT, OBLITERATUS_COPYWRITER_FRAGMENT

logger = logging.getLogger(__name__)

# Day 1 = initial email (personalise-email). Follow-ups at days 3, 7, 14.
SEQUENCE_PLAN = [
    (1, 3, "value_add", "Soft follow-up adding value"),
    (2, 7, "new_pain", "New angle / different pain point"),
    (3, 14, "social_proof", "Social proof / case study angle"),
    (4, 21, "breakup", "Break-up email (optional)"),
]

WARM_SEQUENCE_PLAN = [
    (1, 2, "warm_follow", "Warm follow-up after open"),
    (2, 5, "booking", "Direct booking ask"),
]


class FollowUpSequencer:
    def __init__(self, brain: LuminaraBrainClient | None = None) -> None:
        self.brain = brain or LuminaraBrainClient()

    def generate_sequence(
        self,
        lead: LeadCandidate,
        initial_email: EmailDraft,
        business_dna: BusinessDNA,
        *,
        sequence_length: int = 5,
        conversation_score: Optional[ConversationScore] = None,
        lead_meta: Optional[dict] = None,
    ) -> List[FollowUpEmail]:
        """
        Email 1 is the initial outreach (day 0). Returns follow-ups 2..N.

        If ``conversation_score`` indicates a reply (warming/hot), returns empty —
        hand off to sales-coach instead.
        """
        if conversation_score and conversation_score.trajectory in ("warming", "hot"):
            logger.info("Sequence paused — conversation active, hand off to sales-coach")
            return []

        meta = lead_meta or {}
        branch = resolve_follow_up_plan(meta)
        plan = WARM_SEQUENCE_PLAN if branch == "warm" else SEQUENCE_PLAN

        follow_ups: List[FollowUpEmail] = []
        previous_subject = initial_email.subject_variants[0]

        for idx, (seq_i, day, angle, _label) in enumerate(plan, start=2):
            if idx > sequence_length:
                break
            prompt = FOLLOW_UP_PROMPT.format(
                sequence_index=idx,
                day_offset=day,
                sequence_length=sequence_length,
                previous_subject=previous_subject,
                lead_json=json.dumps(
                    {
                        "business_name": lead.business_name,
                        "hook": initial_email.hook_observation,
                        "industry": lead.industry,
                    },
                    indent=2,
                ),
                dna_json=json.dumps(
                    {"sender": business_dna.identity.business_name},
                    indent=2,
                ),
                OBLITERATUS_COPYWRITER_FRAGMENT=OBLITERATUS_COPYWRITER_FRAGMENT,
            )
            try:
                data = self.brain.complete_json(prompt)
                subject = data.get("subject", f"Re: {previous_subject}")
                body = data.get("body", "")
            except Exception:
                subject, body = self._template_follow_up(
                    idx, day, angle, lead, business_dna, initial_email
                )

            follow_ups.append(
                FollowUpEmail(
                    sequence_index=idx,
                    day_offset=day,
                    subject=subject,
                    body=body,
                    angle=angle,
                    prompt_used=prompt,
                )
            )
            previous_subject = subject

        return follow_ups

    def _template_follow_up(
        self,
        index: int,
        day: int,
        angle: str,
        lead: LeadCandidate,
        dna: BusinessDNA,
        initial: EmailDraft,
    ) -> tuple[str, str]:
        name = lead.business_name
        sender = dna.identity.business_name
        if angle == "value_add":
            return (
                f"Thought of {name} when I saw this",
                f"Hi — following up on my note from last week. "
                f"One pattern we're seeing in {lead.industry}: owners get strong reviews "
                f"but the website doesn't convert that trust into booked calls.\n\n"
                f"Happy to send a 2-minute loom on what we'd test first.\n\n— {sender}",
            )
        if angle == "new_pain":
            return (
                f"Different angle for {name}",
                f"Quick note — if lead flow isn't the priority right now, "
                f"we also help teams stop wasted Google Ads spend. "
                f"Either way, no pressure.\n\n— {sender}",
            )
        if angle == "social_proof":
            return (
                "How a similar business fixed this",
                f"We recently helped a {lead.industry} business in {lead.location} "
                f"turn around the same issue I mentioned ({initial.hook_observation[:80]}…).\n\n"
                f"Open to a short call?\n\n— {sender}",
            )
        return (
            "Closing the loop",
            f"I'll leave you alone after this — if timing improves for {name}, "
            f"reply 'interested' and we'll find 15 minutes.\n\n— {sender}",
        )
