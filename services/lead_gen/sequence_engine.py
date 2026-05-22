"""Klaviyo-inspired sequence logic: branching, suppression, A/B tests, industry campaigns."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Tuple

from services.lead_gen.industry_templates import (
    INDUSTRY_SEQUENCE_TEMPLATES,
    get_template,
    match_template_for_industry,
    render_template_text,
)
from services.lead_gen.lead_metadata import (
    get_engagement,
    is_suppressed,
    parse_lead_meta,
    record_engagement,
)

# In-memory A/B test registry (persisted to profile meta file under LUMINARA_HOME)
_ab_tests: Dict[str, Dict[str, Any]] = {}


@dataclass
class ResolvedStep:
    sequence_index: int
    day_offset: int
    subject: str
    body: str
    angle: str
    skipped: bool = False
    skip_reason: Optional[str] = None


def should_queue_lead(meta: Dict[str, Any]) -> bool:
    """False when bounced/unsubscribed — exclude from all future sends."""
    return not is_suppressed(meta)


def resolve_follow_up_plan(
    meta: Dict[str, Any],
    *,
    use_warm_branch: Optional[bool] = None,
) -> Literal["warm", "standard"]:
    eng = get_engagement(meta)
    if use_warm_branch is None:
        use_warm_branch = bool(eng.get("warm_branch") or eng.get("step_1_opened"))
    return "warm" if use_warm_branch else "standard"


def apply_engagement_branching(
    standard_steps: List[Dict[str, Any]],
    meta: Dict[str, Any],
    warm_steps: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[ResolvedStep], str]:
    """
    If step 1 was opened, skip standard step 2 and use shorter warm sequence instead.
    Returns resolved steps + branch label.
    """
    if is_suppressed(meta):
        return [], "suppressed"

    branch = resolve_follow_up_plan(meta)
    eng = get_engagement(meta)
    resolved: List[ResolvedStep] = []

    if branch == "warm" and warm_steps:
        for i, step in enumerate(warm_steps, start=2):
            resolved.append(
                ResolvedStep(
                    sequence_index=i,
                    day_offset=int(step.get("day_offset", step.get("day", 2))),
                    subject=str(step.get("subject", "")),
                    body=str(step.get("body", "")),
                    angle=str(step.get("angle", "warm_follow")),
                )
            )
        if eng.get("step_1_opened"):
            resolved.insert(
                0,
                ResolvedStep(
                    sequence_index=2,
                    day_offset=0,
                    subject="",
                    body="",
                    angle="branch_note",
                    skipped=True,
                    skip_reason="Step 2 skipped — lead opened step 1; warm sequence applied",
                ),
            )
        return resolved, "warm"

    skip_step_2 = bool(eng.get("step_1_opened"))
    for step in standard_steps:
        idx = int(step.get("sequence_index", step.get("day", 0)))
        if skip_step_2 and idx == 2:
            resolved.append(
                ResolvedStep(
                    sequence_index=idx,
                    day_offset=int(step.get("day_offset", 3)),
                    subject=str(step.get("subject", "")),
                    body=str(step.get("body", "")),
                    angle=str(step.get("angle", "")),
                    skipped=True,
                    skip_reason="Skipped — opener routed to warm branch",
                )
            )
            continue
        resolved.append(
            ResolvedStep(
                sequence_index=idx,
                day_offset=int(step.get("day_offset", 0)),
                subject=str(step.get("subject", "")),
                body=str(step.get("body", "")),
                angle=str(step.get("angle", "")),
            )
        )
    return resolved, "standard"


def resolve_sequence_template(template_id: str) -> IndustrySequenceTemplate:
    """Built-in industry template or YAML file (``yaml:id`` or bare id in sequences/)."""
    tid = template_id.lower().strip()
    if tid.startswith("yaml:"):
        from services.lead_gen.yaml_sequences import get_yaml_template, yaml_to_industry_template

        return yaml_to_industry_template(get_yaml_template(tid))
    from services.lead_gen.yaml_sequences import discover_yaml_sequences, yaml_to_industry_template

    y = discover_yaml_sequences()
    if tid in y and tid not in INDUSTRY_SEQUENCE_TEMPLATES:
        return yaml_to_industry_template(y[tid])
    return get_template(template_id)


def build_template_sequence_payload(
    template_id: str,
    *,
    business_name: str,
    industry: str,
    location: str,
    meta: Dict[str, Any],
) -> Dict[str, Any]:
    tmpl = resolve_sequence_template(template_id)
    tid = template_id.lower().strip().replace("yaml:", "", 1)
    initial_subject = render_template_text(
        tmpl.initial_subject_templates[0],
        business_name=business_name,
        industry=industry,
        location=location,
    )
    standard = []
    for i, step in enumerate(tmpl.follow_ups, start=2):
        standard.append(
            {
                "sequence_index": i,
                "day_offset": step.day_offset,
                "subject": render_template_text(
                    step.subject_template,
                    business_name=business_name,
                    industry=industry,
                    location=location,
                ),
                "body": render_template_text(
                    step.body_template,
                    business_name=business_name,
                    industry=industry,
                    location=location,
                ),
                "angle": step.angle,
                "type": "follow_up",
            }
        )
    warm = []
    for i, step in enumerate(tmpl.warm_follow_ups, start=2):
        warm.append(
            {
                "sequence_index": i,
                "day_offset": step.day_offset,
                "subject": render_template_text(
                    step.subject_template,
                    business_name=business_name,
                    industry=industry,
                    location=location,
                ),
                "body": render_template_text(
                    step.body_template,
                    business_name=business_name,
                    industry=industry,
                    location=location,
                ),
                "angle": step.angle,
                "type": "warm_follow_up",
            }
        )
    branch = resolve_follow_up_plan(meta)
    resolved, branch_label = apply_engagement_branching(standard, meta, warm)
    sequence = [
        {
            "day": 0,
            "subject": initial_subject,
            "body": "",
            "type": "initial",
            "template_id": template_id,
        }
    ]
    for step in resolved:
        if step.skipped:
            sequence.append(
                {
                    "day": step.day_offset,
                    "subject": step.subject,
                    "body": step.body,
                    "angle": step.angle,
                    "sequence_index": step.sequence_index,
                    "skipped": True,
                    "skip_reason": step.skip_reason,
                }
            )
        else:
            sequence.append(
                {
                    "day": step.day_offset,
                    "subject": step.subject,
                    "body": step.body,
                    "angle": step.angle,
                    "sequence_index": step.sequence_index,
                    "type": "warm_follow_up" if branch_label == "warm" else "follow_up",
                }
            )
    return {
        "template_id": template_id if template_id.startswith("yaml:") else tid,
        "campaign_id": f"lumi-{tid}-starter",
        "branch": branch_label,
        "sequence": sequence,
        "initial_subjects": [
            render_template_text(s, business_name=business_name, industry=industry, location=location)
            for s in tmpl.initial_subject_templates
        ],
    }


def assign_industry_campaign(industry: str) -> str:
    tid = match_template_for_industry(industry)
    return f"lumi-{tid}-starter"


@dataclass
class AbTestConfig:
    test_id: str
    profile_id: str
    name: str
    variant_a_template: str
    variant_b_template: str
    lead_ids: List[str] = field(default_factory=list)
    created_at: str = ""
    winner: Optional[str] = None
    metrics: Dict[str, Dict[str, float]] = field(default_factory=dict)


def create_ab_test(
    profile_id: str,
    lead_ids: List[str],
    *,
    variant_a_template: str = "trades",
    variant_b_template: str = "legal",
    name: str = "Subject sequence A/B",
) -> AbTestConfig:
    test_id = uuid.uuid4().hex[:12]
    cfg = AbTestConfig(
        test_id=test_id,
        profile_id=profile_id,
        name=name,
        variant_a_template=variant_a_template,
        variant_b_template=variant_b_template,
        lead_ids=list(lead_ids),
        created_at=datetime.now(timezone.utc).isoformat(),
        metrics={
            "A": {"sent": 0, "opened": 0, "replied": 0},
            "B": {"sent": 0, "opened": 0, "replied": 0},
        },
    )
    _ab_tests[test_id] = {
        "test_id": test_id,
        "profile_id": profile_id,
        "name": name,
        "variant_a_template": variant_a_template,
        "variant_b_template": variant_b_template,
        "lead_ids": lead_ids,
        "created_at": cfg.created_at,
        "winner": None,
        "metrics": cfg.metrics,
    }
    return cfg


def assign_lead_to_ab_variant(lead_index: int) -> str:
    return "A" if lead_index % 2 == 0 else "B"


def record_ab_metric(test_id: str, variant: str, event: Literal["sent", "opened", "replied"]) -> None:
    test = _ab_tests.get(test_id)
    if not test:
        return
    m = test.setdefault("metrics", {}).setdefault(variant, {"sent": 0, "opened": 0, "replied": 0})
    m[event] = m.get(event, 0) + 1


def evaluate_ab_winner(test_id: str, *, min_sends: int = 5) -> Dict[str, Any]:
    test = _ab_tests.get(test_id)
    if not test:
        raise ValueError(f"A/B test not found: {test_id}")
    metrics = test.get("metrics") or {}

    def rate(variant: str, num: str, den: str) -> float:
        m = metrics.get(variant) or {}
        d = m.get(den, 0) or 0
        if d < min_sends:
            return -1.0
        return (m.get(num, 0) or 0) / d

    open_a = rate("A", "opened", "sent")
    open_b = rate("B", "opened", "sent")
    reply_a = rate("A", "replied", "sent")
    reply_b = rate("B", "replied", "sent")
    score_a = open_a * 0.4 + reply_a * 0.6
    score_b = open_b * 0.4 + reply_b * 0.6
    winner: Optional[str] = None
    if score_a >= 0 and score_b >= 0:
        winner = "A" if score_a >= score_b else "B"
    test["winner"] = winner
    return {
        "test_id": test_id,
        "metrics": metrics,
        "winner": winner,
        "scores": {"A": score_a, "B": score_b},
        "ready": score_a >= 0 and score_b >= 0,
    }


def merge_engagement_from_notes(research_notes: Optional[str]) -> Dict[str, Any]:
    return parse_lead_meta(research_notes)
