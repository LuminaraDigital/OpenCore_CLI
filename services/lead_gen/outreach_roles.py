"""Outreach role playbooks (recruiter, B2B sales, founder) — AI-cold-outreach style."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class OutreachRoleTemplate:
    id: str
    name: str
    default_goal: str
    tone_hint: str
    example_messages: List[str]


OUTREACH_ROLES: Dict[str, OutreachRoleTemplate] = {
    "b2b_sales": OutreachRoleTemplate(
        id="b2b_sales",
        name="B2B sales",
        default_goal="Book a 15-minute discovery call to discuss qualified lead flow.",
        tone_hint="Direct, outcome-led, one clear pain + proof. Australian English when relevant.",
        example_messages=[
            "Hi {{name}} — noticed {{company}} ranks well locally but booking isn't obvious on mobile. Worth a quick call?",
            "We help {{industry}} owners in {{location}} turn reviews into booked jobs — 15 min this week?",
        ],
    ),
    "recruiter": OutreachRoleTemplate(
        id="recruiter",
        name="Recruiter",
        default_goal="Start a conversation about a relevant role or talent introduction.",
        tone_hint="Warm, specific about the person's background, no generic praise.",
        example_messages=[
            "Hi {{name}} — your work on {{topic}} stood out. Open to a brief chat about roles in {{location}}?",
            "I'm placing senior {{role}} talent — your profile maps well. Worth 10 minutes?",
        ],
    ),
    "founder": OutreachRoleTemplate(
        id="founder",
        name="Startup founder (customer dev)",
        default_goal="Validate problem/solution fit and invite a short founder-to-founder chat.",
        tone_hint="Curious, low-pressure, ask one sharp question about their workflow.",
        example_messages=[
            "Hi {{name}} — building for {{industry}} teams like {{company}}. What's your biggest bottleneck on {{pain}}?",
            "Not pitching yet — learning how {{company}} handles {{pain}}. Open to 12 min?",
        ],
    ),
}


def list_outreach_roles() -> List[Dict[str, Any]]:
    return [
        {
            "id": r.id,
            "name": r.name,
            "default_goal": r.default_goal,
            "tone_hint": r.tone_hint,
            "example_messages": r.example_messages,
        }
        for r in OUTREACH_ROLES.values()
    ]


def get_outreach_role(role_id: Optional[str]) -> Optional[OutreachRoleTemplate]:
    if not role_id:
        return None
    return OUTREACH_ROLES.get(role_id.lower().strip().replace(" ", "_"))


def merge_outreach_context(
    *,
    role_id: Optional[str],
    goal: Optional[str],
    example_messages: Optional[List[str]],
) -> Dict[str, Any]:
    role = get_outreach_role(role_id)
    examples = list(example_messages or [])
    if role:
        if not goal:
            goal = role.default_goal
        if not examples:
            examples = list(role.example_messages)
    return {
        "role_id": role.id if role else role_id,
        "role_name": role.name if role else None,
        "goal": goal or "",
        "example_messages": examples,
        "tone_hint": role.tone_hint if role else "",
    }
