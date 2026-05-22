"""GRPO reward functions for Luminara marketing ReAct outputs."""

from __future__ import annotations

import re
from typing import Callable, Dict

from training.react_format import extract_fit_score, has_react_format

SPECIFICITY_PATTERNS = [
    re.compile(r"\d+"),
    re.compile(r"\$[\d,]+"),
    re.compile(r"\d{4}-\d{2}-\d{2}"),
    re.compile(r"\d+\.\d+"),
]


def luminara_accuracy_reward(output: str, reference: str, task_type: str) -> float:
    """Reward for achieving the right marketing outcome."""
    if task_type == "lead_qualification":
        pred = extract_fit_score(output)
        ref = extract_fit_score(reference)
        if pred is None or ref is None:
            return 0.3
        return 1.0 if abs(pred - ref) <= 1 else 0.3

    if task_type == "email_personalisation":
        markers = ("I noticed", "Your ", "You recently", "your Google")
        return 1.0 if any(m in output for m in markers) else 0.2

    if task_type == "marketing_intelligence":
        causal = ("because", "likely caused", "dropped due to", "seasonal")
        return 1.0 if any(c in output.lower() for c in causal) else 0.35

    if task_type == "ads_waste_detection":
        waste = ("waste", "ROAS", "quality score", "pause", "negative keyword")
        return 1.0 if any(w.lower() in output.lower() for w in waste) else 0.3

    if task_type == "follow_up_scoring":
        if re.search(r"probability|%\s*likely|conversion", output, re.I):
            return 1.0
        return 0.25

    return 0.5


def luminara_format_reward(output: str) -> float:
    """Reward correct ReAct structure (Think + Act)."""
    return 1.0 if has_react_format(output) else 0.1


def luminara_specificity_reward(output: str) -> float:
    """Reward concrete numbers, dates, and currency."""
    hits = sum(1 for pat in SPECIFICITY_PATTERNS if pat.search(output))
    return min(1.0, hits * 0.33)


def combined_reward(
    output: str,
    reference: str,
    task_type: str,
    *,
    weights: Dict[str, float] | None = None,
) -> float:
    w = weights or {"accuracy": 0.5, "format": 0.3, "specificity": 0.2}
    scores = {
        "accuracy": luminara_accuracy_reward(output, reference, task_type),
        "format": luminara_format_reward(output),
        "specificity": luminara_specificity_reward(output),
    }
    return sum(scores[k] * w[k] for k in w)


REWARD_REGISTRY: Dict[str, Callable[..., float]] = {
    "luminara_accuracy": luminara_accuracy_reward,
    "luminara_format": luminara_format_reward,
    "luminara_specificity": luminara_specificity_reward,
}
