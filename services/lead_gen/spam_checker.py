"""Deliverability preflight — spam phrases (cold outbound skills pattern)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

# High-risk phrases (not exhaustive — tuned for B2B cold email)
_SPAM_PATTERNS: List[Tuple[str, int, str]] = [
    (r"\bfree\b", 8, "Triggers promo filters"),
    (r"\b100\s*%\b", 10, "Absolute claims"),
    (r"\bguarantee\b", 7, "Overpromise language"),
    (r"\bact now\b", 9, "Urgency spam signal"),
    (r"\blimited time\b", 8, "Urgency spam signal"),
    (r"\bclick here\b", 12, "Generic CTA — use a real link label"),
    (r"\bunsubscribe\b.*\bclick\b", 6, "Awkward compliance phrasing"),
    (r"\$\$\$", 15, "Money symbols"),
    (r"\bwinner\b", 10, "Lottery-style"),
    (r"\bdear (?:sir|madam|friend)\b", 6, "Generic salutation"),
    (r"\bdear customer\b", 8, "Generic salutation"),
    (r"!!!+", 10, "Excessive punctuation"),
    (r"\bno obligation\b", 5, "Sales cliché"),
    (r"\bincrease your (?:sales|revenue)\b", 6, "Generic pitch"),
    (r"\bseo services\b", 5, "Overused cold pitch"),
    (r"http://", 4, "Prefer https links"),
]

_LINK_RE = re.compile(r"https?://[^\s<>\"]+", re.I)
_ALL_CAPS_RE = re.compile(r"\b[A-Z]{4,}\b")


def check_email_copy(subject: str, body: str) -> Dict[str, Any]:
    """
    Score 0–100 (100 = clean). Returns issues list for UI and copilot.
    """
    text = f"{subject}\n{body}"
    score = 100
    issues: List[Dict[str, Any]] = []

    for pattern, weight, hint in _SPAM_PATTERNS:
        if re.search(pattern, text, re.I):
            score -= weight
            issues.append({"pattern": pattern, "penalty": weight, "hint": hint})

    links = _LINK_RE.findall(body or "")
    if len(links) > 3:
        score -= min(20, (len(links) - 3) * 5)
        issues.append(
            {
                "pattern": "link_count",
                "penalty": 15,
                "hint": f"Too many links ({len(links)}) — keep ≤3 for cold email",
            }
        )

    caps = _ALL_CAPS_RE.findall(subject or "")
    if caps:
        score -= 8
        issues.append(
            {
                "pattern": "caps_subject",
                "penalty": 8,
                "hint": "Avoid ALL CAPS words in subject",
            }
        )

    words = len((body or "").split())
    if words > 180:
        score -= 10
        issues.append(
            {
                "pattern": "length",
                "penalty": 10,
                "hint": f"Body is long ({words} words) — aim for <150 for cold outreach",
            }
        )
    if words < 25 and words > 0:
        score -= 5
        issues.append(
            {
                "pattern": "short",
                "penalty": 5,
                "hint": "Very short body — add one concrete value line",
            }
        )

    score = max(0, min(100, score))
    grade = "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D"
    return {
        "score": score,
        "grade": grade,
        "issues": issues,
        "link_count": len(links),
        "word_count": words,
        "ready_to_send": score >= 70 and not any(i["penalty"] >= 12 for i in issues),
    }
