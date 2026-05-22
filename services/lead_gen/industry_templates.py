"""Starter outreach sequences by industry (one-click campaign load)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class SequenceStepTemplate:
    day_offset: int
    angle: str
    subject_template: str
    body_template: str


@dataclass(frozen=True)
class IndustrySequenceTemplate:
    id: str
    name: str
    industry_tags: List[str]
    description: str
    initial_subject_templates: List[str]
    follow_ups: List[SequenceStepTemplate]
    warm_follow_ups: List[SequenceStepTemplate]


def _step(day: int, angle: str, subject: str, body: str) -> SequenceStepTemplate:
    return SequenceStepTemplate(day, angle, subject, body)


INDUSTRY_SEQUENCE_TEMPLATES: Dict[str, IndustrySequenceTemplate] = {
    "trades": IndustrySequenceTemplate(
        id="trades",
        name="Trades & HVAC",
        industry_tags=["trades", "hvac", "plumbing", "electrical", "construction"],
        description="Local service businesses — trust, reviews, and booked jobs.",
        initial_subject_templates=[
            "{business_name} — quick idea for more booked jobs",
            "Noticed {business_name} on Google — 15 min?",
            "Local {industry} teams we help in {location}",
        ],
        follow_ups=[
            _step(3, "value_add", "One pattern we're seeing with {industry} crews", "Following up — many {industry} owners get strong Google reviews but the site doesn't make booking obvious. Happy to share a 2-minute checklist."),
            _step(7, "new_pain", "Different angle for {business_name}", "If lead flow isn't the priority, we also help trim wasted Google Ads spend on trade keywords."),
            _step(14, "social_proof", "How a similar {industry} business fixed this", "We recently helped a {industry} team in {location} turn reviews into more booked calls."),
            _step(21, "breakup", "Closing the loop — {business_name}", "I'll leave you alone after this — reply 'interested' if timing improves."),
        ],
        warm_follow_ups=[
            _step(2, "warm_follow", "Thanks for opening — {business_name}", "Saw you had a chance to read my note — worth a quick 15-minute call this week?"),
            _step(5, "booking", "Two times for a short call?", "Happy to work around your on-site schedule — Tuesday or Thursday morning work?"),
        ],
    ),
    "legal": IndustrySequenceTemplate(
        id="legal",
        name="Legal & Professional Services",
        industry_tags=["legal", "law", "accounting", "financial"],
        description="Professional firms — credibility, compliance tone, referral growth.",
        initial_subject_templates=[
            "{business_name} — practice growth question",
            "Thought of {business_name} after a {location} matter",
            "Quick note for {business_name}",
        ],
        follow_ups=[
            _step(4, "value_add", "Resource for {business_name}", "Sharing a short note on how firms like yours clarify positioning without sounding generic."),
            _step(10, "new_pain", "Referral pipeline angle", "If inbound isn't the bottleneck, we also help professional practices tighten referral follow-up."),
            _step(18, "breakup", "Last note — {business_name}", "No pressure — reply if you'd like a brief discovery call."),
        ],
        warm_follow_ups=[
            _step(2, "warm_follow", "Following up — {business_name}", "Thanks for taking a look — open to a 20-minute call to see if there's a fit?"),
            _step(6, "booking", "Calendar link?", "I can send two times that work across {location}."),
        ],
    ),
    "dental": IndustrySequenceTemplate(
        id="dental",
        name="Dental & Allied Health",
        industry_tags=["dental", "healthcare", "allied health", "medical", "clinic"],
        description="Clinics — reviews, new patient flow, local SEO.",
        initial_subject_templates=[
            "{business_name} — new patient visibility",
            "Your Google presence — {business_name}",
            "{location} clinic — quick idea",
        ],
        follow_ups=[
            _step(3, "value_add", "Patient booking friction", "Many clinics with strong ratings still lose bookings when the site hides the 'book now' path."),
            _step(8, "social_proof", "Similar clinic in {location}", "We helped a {industry} practice turn review trust into steadier consult requests."),
            _step(16, "breakup", "Last check-in", "Happy to share one actionable tip even if we don't work together."),
        ],
        warm_follow_ups=[
            _step(2, "warm_follow", "Quick follow-up — {business_name}", "Glad you saw the note — worth a short call about new patient flow?"),
            _step(5, "booking", "15 minutes with our team?", "We can walk through one quick win for {business_name}."),
        ],
    ),
    "ecommerce": IndustrySequenceTemplate(
        id="ecommerce",
        name="E-commerce & Retail",
        industry_tags=["ecommerce", "retail", "shopify", "dtc", "online store"],
        description="DTC brands — ROAS, email/SMS gaps, CRO.",
        initial_subject_templates=[
            "{business_name} — ROAS / retention quick scan",
            "Saw {business_name} online — idea for Q2",
            "E-commerce growth note for {business_name}",
        ],
        follow_ups=[
            _step(3, "value_add", "Cart & retention pattern", "Sharing one pattern: strong ad spend with weak post-click clarity on the hero offer."),
            _step(7, "new_pain", "Email/SMS angle", "If paid is healthy, we often find quick wins in lifecycle email before scaling spend."),
            _step(14, "breakup", "Closing the loop", "Reply if you'd like a 20-minute audit outline."),
        ],
        warm_follow_ups=[
            _step(2, "warm_follow", "Thanks for reading — {business_name}", "Open to a short call on retention and ROAS?"),
            _step(4, "booking", "Quick audit call?", "We can outline 2–3 tests for {business_name} this week."),
        ],
    ),
    "hospitality": IndustrySequenceTemplate(
        id="hospitality",
        name="Hospitality & Venues",
        industry_tags=["hospitality", "restaurant", "cafe", "hotel", "venue", "food"],
        description="Venues — local discovery, reviews, events & bookings.",
        initial_subject_templates=[
            "{business_name} — local discovery idea",
            "Weeknight bookings — {business_name}",
            "{location} venue — quick note",
        ],
        follow_ups=[
            _step(4, "value_add", "Discovery vs reviews", "Strong Instagram doesn't always translate to Google discovery for '{location} restaurant/near me'."),
            _step(10, "social_proof", "Venue case study", "We helped a similar venue lift direct bookings from search."),
            _step(18, "breakup", "Last note", "Reply 'interested' if timing improves."),
        ],
        warm_follow_ups=[
            _step(2, "warm_follow", "Following up — {business_name}", "Thanks for opening — worth a quick chat about local visibility?"),
            _step(5, "booking", "Short call this week?", "Happy to share one tactical idea for {business_name}."),
        ],
    ),
}


def list_templates() -> List[Dict[str, Any]]:
    builtin = [
        {
            "id": t.id,
            "name": t.name,
            "industry_tags": t.industry_tags,
            "description": t.description,
            "steps": 1 + len(t.follow_ups),
            "warm_steps": len(t.warm_follow_ups),
            "source": "builtin",
        }
        for t in INDUSTRY_SEQUENCE_TEMPLATES.values()
    ]
    try:
        from services.lead_gen.yaml_sequences import list_yaml_templates

        yaml_rows = list_yaml_templates()
        ids = {r["id"] for r in builtin}
        for row in yaml_rows:
            if row["id"] not in ids:
                builtin.append(row)
    except Exception:
        pass
    return builtin


def get_template(template_id: str) -> IndustrySequenceTemplate:
    key = template_id.lower().strip()
    if key not in INDUSTRY_SEQUENCE_TEMPLATES:
        raise ValueError(f"Unknown template: {template_id}")
    return INDUSTRY_SEQUENCE_TEMPLATES[key]


def match_template_for_industry(industry: str) -> str:
    low = (industry or "").lower()
    for tid, tmpl in INDUSTRY_SEQUENCE_TEMPLATES.items():
        for tag in tmpl.industry_tags:
            if tag in low or low in tag:
                return tid
    return "trades"


def render_template_text(template: str, *, business_name: str, industry: str, location: str) -> str:
    return (
        template.replace("{business_name}", business_name or "your business")
        .replace("{industry}", industry or "your industry")
        .replace("{location}", location or "your area")
    )
