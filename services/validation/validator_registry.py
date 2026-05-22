"""Validator configurations per marketing task type."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

PEER_A_SYSTEM = """You are a business owner who has hired Luminara Digital to handle your marketing.
You are reviewing the output of a task your AI marketing team just completed.
Evaluate from the perspective of: would this output genuinely help your business?
Is it specific to your situation? Does it feel professional? Would you use it?

Respond with JSON only:
{
  "complete": true|false,
  "quality_score": 0.0-1.0,
  "reasoning": "one paragraph",
  "recommended_action": "approve|review|reject|continue"
}
"""

SPECIALIST_PROMPTS: Dict[str, str] = {
    "lead_gen": (
        "You are an expert cold email strategist. Evaluate technical quality: specificity, "
        "personalisation, CTA strength, subject line effectiveness."
    ),
    "cold_email": (
        "You are an expert cold email strategist. Evaluate technical quality: specificity, "
        "personalisation, CTA strength, subject line effectiveness."
    ),
    "seo_audit": (
        "You are a technical SEO expert. Evaluate: keyword targeting accuracy, content quality, "
        "technical correctness, actionability of recommendations."
    ),
    "seo": (
        "You are a technical SEO expert. Evaluate: keyword targeting accuracy, content quality, "
        "technical correctness, actionability of recommendations."
    ),
    "ads_audit": (
        "You are a Google Ads specialist. Evaluate: bid strategy correctness, waste identification "
        "accuracy, copy effectiveness, targeting logic."
    ),
    "ads_optim": (
        "You are a Google Ads specialist. Evaluate: bid strategy correctness, waste identification "
        "accuracy, copy effectiveness, targeting logic."
    ),
    "analytics": (
        "You are a GA4 expert. Evaluate: anomaly detection accuracy, causal reasoning quality, "
        "action recommendation relevance."
    ),
    "weekly_report": (
        "You are a marketing director presenting to a board. Evaluate: clarity for a non-technical "
        "audience, insight depth, actionability."
    ),
    "report": (
        "You are a marketing director presenting to a board. Evaluate: clarity for a non-technical "
        "audience, insight depth, actionability."
    ),
    "content": (
        "You are a direct-response copywriter. Evaluate: persuasiveness, clarity, brand voice "
        "consistency, conversion potential."
    ),
    "lead_scoring": (
        "You are a sales operations expert. Evaluate: scoring rubric clarity, evidence use, "
        "ranking logic, and actionability for outreach."
    ),
    "email_draft": (
        "You are a direct-response copywriter. Evaluate: persuasiveness, clarity, brand voice "
        "consistency, conversion potential."
    ),
    "outreach": (
        "You are an expert cold email strategist. Evaluate technical quality: specificity, "
        "personalisation, CTA strength, subject line effectiveness."
    ),
}

PEER_B_JSON_SUFFIX = """

Respond with JSON only:
{
  "complete": true|false,
  "quality_score": 0.0-1.0,
  "reasoning": "one paragraph",
  "recommended_action": "approve|review|reject|continue"
}
"""


@dataclass
class ValidatorConfig:
    role: str
    system_prompt_template: str
    model: str = "luminara-brain-fast"
    temperature: float = 0.25
    max_tokens: int = 1024


class ValidatorRegistry:
    def __init__(self) -> None:
        self._registry: Dict[str, List[ValidatorConfig]] = {}
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        for task_type in (
            "lead_gen",
            "cold_email",
            "seo_audit",
            "ads_audit",
            "weekly_report",
            "content",
            "lead_scoring",
            "report",
            "email_draft",
            "outreach",
            "seo",
            "ads_optim",
            "analytics",
        ):
            self._registry[task_type] = self._build_for_type(task_type)

    def _build_for_type(self, task_type: str) -> List[ValidatorConfig]:
        specialist = SPECIALIST_PROMPTS.get(task_type, SPECIALIST_PROMPTS["content"])
        return [
            ValidatorConfig(role="primary", system_prompt_template="", model="luminara-brain-fast"),
            ValidatorConfig(role="peer_a_client", system_prompt_template=PEER_A_SYSTEM),
            ValidatorConfig(
                role="peer_b_specialist",
                system_prompt_template=specialist + PEER_B_JSON_SUFFIX,
            ),
            ValidatorConfig(
                role="aggregator",
                system_prompt_template="",
                model="luminara-brain-balanced",
                temperature=0.15,
            ),
        ]

    def get_validators(self, task_type: str) -> List[ValidatorConfig]:
        key = task_type or "content"
        if key not in self._registry:
            self._registry[key] = self._build_for_type(key)
        return list(self._registry[key])

    def register_validator(self, task_type: str, config: ValidatorConfig) -> None:
        self._registry.setdefault(task_type, []).append(config)

    def update_validator_prompt(self, task_type: str, role: str, new_prompt: str) -> bool:
        configs = self.get_validators(task_type)
        for c in configs:
            if c.role == role:
                c.system_prompt_template = new_prompt
                return True
        return False

    def specialist_prompt(self, task_type: str) -> str:
        return SPECIALIST_PROMPTS.get(task_type, SPECIALIST_PROMPTS["content"]) + PEER_B_JSON_SUFFIX


_registry: ValidatorRegistry | None = None


def get_registry() -> ValidatorRegistry:
    global _registry
    if _registry is None:
        _registry = ValidatorRegistry()
    return _registry
