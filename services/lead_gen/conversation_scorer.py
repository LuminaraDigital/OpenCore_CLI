"""SalesRLAgent-inspired conversation scoring."""

from __future__ import annotations

import json
import logging
import re

from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.models import ConversationScore, LeadCandidate, Message
from services.lead_gen.prompts import CONVERSATION_SCORING_PROMPT

logger = logging.getLogger(__name__)

_POSITIVE_PATTERNS = [
    (r"\b(price|pricing|cost|budget)\b", "Asked about pricing"),
    (r"\b(timeline|when can|next week|this month)\b", "Mentioned specific timeline"),
    (r"\b(call|meeting|calendar|book)\b", "Interested in a meeting"),
    (r"\b(need|looking for|help with)\b", "Referred to a specific pain"),
]

_NEGATIVE_PATTERNS = [
    (r"\bnot right now\b", "Used 'not right now'"),
    (r"\bno thanks\b", "Declined politely"),
    (r"\bunsubscribe\b", "Asked to be removed"),
    (r"\btoo expensive\b", "Price objection"),
]


class ConversationScorer:
    def __init__(self, brain: LuminaraBrainClient | None = None) -> None:
        self.brain = brain or LuminaraBrainClient()

    def score_conversation(
        self, thread: list[Message], lead: LeadCandidate
    ) -> ConversationScore:
        prompt = CONVERSATION_SCORING_PROMPT.format(
            lead_json=json.dumps(
                {
                    "business_name": lead.business_name,
                    "industry": lead.industry,
                    "fit_score": lead.fit_score,
                },
                indent=2,
            ),
            thread_json=json.dumps(
                [{"role": m.role, "content": m.content, "sent_at": m.sent_at} for m in thread],
                indent=2,
            ),
        )

        try:
            data = self.brain.complete_json(prompt)
            return ConversationScore(
                probability_score=int(data.get("probability_score", 50)),
                trajectory=data.get("trajectory", "stable"),  # type: ignore[arg-type]
                positive_signals=list(data.get("positive_signals", [])),
                negative_signals=list(data.get("negative_signals", [])),
                recommended_next_action=data.get("recommended_next_action", "Follow up"),
                urgency=data.get("urgency", "warm"),  # type: ignore[arg-type]
                suggested_response_draft=data.get("suggested_response_draft"),
                prompt_used=prompt,
            )
        except Exception as exc:
            logger.warning("Brain scoring failed, using heuristics: %s", exc)
            return self._heuristic_score(thread, prompt)

    def _heuristic_score(self, thread: list[Message], prompt: str) -> ConversationScore:
        text = " ".join(m.content.lower() for m in thread)
        positive: list[str] = []
        negative: list[str] = []
        for pattern, label in _POSITIVE_PATTERNS:
            if re.search(pattern, text):
                positive.append(label)
        for pattern, label in _NEGATIVE_PATTERNS:
            if re.search(pattern, text):
                negative.append(label)

        score = 50 + len(positive) * 12 - len(negative) * 18
        score = max(0, min(100, score))

        if score >= 80:
            trajectory, urgency = "hot", "hot"
        elif score >= 60:
            trajectory, urgency = "warming", "warm"
        elif score >= 40:
            trajectory, urgency = "stable", "warm"
        elif score >= 20:
            trajectory, urgency = "cooling", "cold"
        else:
            trajectory, urgency = "lost", "cold"

        next_action = "Book a call while interest is high" if urgency == "hot" else "Send a short value-add follow-up"
        draft = None
        if urgency in ("hot", "warm") and thread:
            draft = (
                "Thanks for getting back to me — happy to walk through what we'd change "
                "in the first 30 days. Does Tuesday or Thursday work for a 15-minute call?"
            )

        return ConversationScore(
            probability_score=score,
            trajectory=trajectory,  # type: ignore[arg-type]
            positive_signals=positive,
            negative_signals=negative,
            recommended_next_action=next_action,
            urgency=urgency,  # type: ignore[arg-type]
            suggested_response_draft=draft,
            prompt_used=prompt,
        )
