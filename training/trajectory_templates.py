"""Template generators for Luminara marketing ReAct trajectories."""

from __future__ import annotations

from typing import Any, Dict, List

from training.react_format import (
    assistant_turn,
    build_trajectory,
    tool_output_turn,
    user_turn,
)

# Australian business seeds (realistic example.au URLs for training)
AU_BUSINESSES = [
    ("Harbour Dental Group", "https://harbourdental.example.au", "Melbourne VIC", "Allied Health", 8),
    ("Summit Legal Partners", "https://summitlegal.example.au", "Sydney NSW", "Legal", 7),
    ("CoolFlow HVAC", "https://coolflowhvac.example.au", "Brisbane QLD", "HVAC & trades", 8),
    ("The Coastal Plate", "https://coastalplate.example.au", "Perth WA", "Hospitality", 6),
    ("BrightPath Accounting", "https://brightpathacct.example.au", "Melbourne VIC", "Professional services", 7),
    ("Northside Physio", "https://northsidephysio.example.au", "Adelaide SA", "Allied Health", 8),
    ("Metro Family Law", "https://metrofamilylaw.example.au", "Sydney NSW", "Legal", 7),
    ("Spark Electrical", "https://sparkelectrical.example.au", "Gold Coast QLD", "HVAC & trades", 7),
    ("GreenLeaf Dental", "https://greenleafdental.example.au", "Canberra ACT", "Allied Health", 9),
    ("Urban Smiles", "https://urbansmiles.example.au", "Melbourne VIC", "Allied Health", 8),
]


def lead_qualification_trajectory(idx: int, biz: tuple) -> Dict[str, Any]:
    name, url, loc, industry, score = biz
    return build_trajectory(
        f"luminara_lead_{idx:04d}",
        [
            user_turn(
                f"Research this business and qualify it against our ICP: {url} ({name}, {loc})"
            ),
            assistant_turn(
                f"Think: I need website signals for ICP match — industry, marketing maturity, local presence.\n"
                f"Act: web_fetch\n```\ncurl -sL {url}\n```"
            ),
            tool_output_turn(
                f"Homepage: '{industry}' practice in {loc}. Copyright 2021. No blog. No visible Meta/Google tag."
            ),
            assistant_turn(
                f"Think: Industry '{industry}' matches healthcare/legal/trades ICP. Site age suggests under-invested digital.\n"
                f"Act: check_google_reviews\n```\n{name} google reviews\n```"
            ),
            tool_output_turn(
                "47 reviews, 4.1 average, last review 14 days ago. Two 3-star reviews unanswered."
            ),
            assistant_turn(
                f"Think: Active patient/client base; reputation gap (4.1, unanswered negatives). No ads detected earlier.\n"
                f"Act: answer\n```\nfit_score={score}, reasoning='{industry} ICP match in {loc}, active reviews, digital marketing gap'\n```"
            ),
        ],
        task_type="lead_qualification",
        reviewed=idx % 10 == 0,
    )


def email_personalisation_trajectory(idx: int, biz: tuple) -> Dict[str, Any]:
    name, url, loc, industry, _ = biz
    return build_trajectory(
        f"luminara_email_{idx:04d}",
        [
            user_turn(
                f"Write a personalised cold email for qualified lead {name} ({url}). "
                f"Observation: unanswered 3-star reviews; no Google Ads."
            ),
            assistant_turn(
                f"Think: Lead with a specific observation (reviews), tie to reputation + patient acquisition.\n"
                f"Act: draft_subjects\n```\nA: Quick question about {name}'s Google reviews\n"
                f"B: {name} — 47 reviews but two unanswered negatives\n```"
            ),
            tool_output_turn("Subject B is more specific; use B for body hook."),
            assistant_turn(
                f"Think: Opening must cite 47 reviews + unanswered negatives; CTA low friction.\n"
                f"Act: draft_email\n```\n"
                f"Subject: {name} — 47 reviews but two unanswered negatives\n\n"
                f"Hi — I noticed {name} has strong review volume in {loc}, but two recent 3-star "
                f"reviews are still unanswered. That often costs {industry.lower()} practices "
                f"high-intent patients. We help similar businesses tighten reputation + local visibility. "
                f"Worth a 10-minute call?\n\n"
                f"P.S. Happy to share what peers in {loc} fixed first — usually response workflow, not budget.\n```"
            ),
            tool_output_turn("Draft approved structure."),
            assistant_turn(
                "Think: PS targets fear of big spend — positions quick win.\n"
                "Act: answer\n```\nangle=reputation_gap, trigger=empathy+specificity\n```"
            ),
        ],
        task_type="email_personalisation",
        reviewed=idx % 10 == 0,
    )


def marketing_intelligence_trajectory(idx: int) -> Dict[str, Any]:
    drop = 18 + (idx % 12)
    return build_trajectory(
        f"luminara_intel_{idx:04d}",
        [
            user_turn(
                "Analyse GA4 snippet: sessions -22% WoW, organic -31%, paid stable, "
                "Melbourne geo -40%, blog /pricing -55%."
            ),
            assistant_turn(
                "Think: Organic + blog collapse suggests SERP/content issue, not paid.\n"
                "Act: check_search_console\n```\nquery: impressions trend 28d\n```"
            ),
            tool_output_turn(
                f"Impressions -28% WoW; avg position slipped 4.2 → 6.1 on 12 money keywords."
            ),
            assistant_turn(
                f"Think: Ranking loss explains organic drop; Melbourne geo aligns with local pack pressure.\n"
                f"Act: check_calendar\n```\nany campaign or site change last 14d?\n```"
            ),
            tool_output_turn("No paid changes. CMS publish freeze since 2026-05-01."),
            assistant_turn(
                f"Think: Likely algorithm/rank decay + stale content, not seasonality alone.\n"
                f"Act: answer\n```\n"
                f"primary_cause=organic_rank_loss, impact_estimate=-{drop}% qualified sessions, "
                f"action=refresh top 5 commercial pages + local landing pages within 14 days\n```"
            ),
        ],
        task_type="marketing_intelligence",
        reviewed=idx % 10 == 0,
    )


def ads_waste_trajectory(idx: int) -> Dict[str, Any]:
    waste_pct = 15 + (idx % 20)
    roas = round(1.8 + (idx % 5) * 0.3, 1)
    return build_trajectory(
        f"luminara_ads_{idx:04d}",
        [
            user_turn(
                "Google Ads: $4,200 spend, ROAS 2.1, 34% spend on search terms with 0 conversions, "
                "keyword 'dentist near me' QS 4, CPA $89."
            ),
            assistant_turn(
                "Think: Zero-conv terms are immediate waste; QS 4 inflates CPC on core term.\n"
                "Act: query_search_terms\n```\nfilter: conversions=0, cost>50\n```"
            ),
            tool_output_turn(
                f"$1,428 on 12 terms with 0 conv ({waste_pct}% of spend). "
                "'cheap dentist', 'dental jobs' dominate."
            ),
            assistant_turn(
                "Think: Add negatives for jobs/cheap; split brand vs non-brand; improve QS via ad relevance.\n"
                "Act: recommend_bids\n```\ncalc ROAS if waste reallocated to top 3 conv terms\n```"
            ),
            tool_output_turn(f"Projected ROAS {roas} (+0.4) if waste paused and budget shifted."),
            assistant_turn(
                f"Think: Pause waste list, negatives, RSA test on 'dentist near me' with location insert.\n"
                f"Act: answer\n```\n"
                f"waste_pct={waste_pct}, action=pause_12_terms+negatives, expected_roas={roas}\n```"
            ),
        ],
        task_type="ads_waste_detection",
        reviewed=idx % 10 == 0,
    )


def follow_up_scoring_trajectory(idx: int) -> Dict[str, Any]:
    positive = idx % 3 != 0
    prob = 72 if positive else 22
    return build_trajectory(
        f"luminara_followup_{idx:04d}",
        [
            user_turn(
                "Score this reply thread:\n"
                + (
                    "Lead: 'Can you send pricing and when could we start?'\n"
                    if positive
                    else "Lead: 'Not now, maybe Q4.'\n"
                )
            ),
            assistant_turn(
                "Think: Identify buying signals vs deferral language.\n"
                "Act: classify_signals\n```\nextract intent markers\n```"
            ),
            tool_output_turn(
                "Positive: timeline, pricing request."
                if positive
                else "Negative: deferral, no timeline, no pain restated."
            ),
            assistant_turn(
                f"Think: {'High intent — schedule call within 48h' if positive else 'Nurture — 90-day check-in'}.\n"
                f"Act: answer\n```\n"
                f"conversion_probability={prob}%, urgency={'high' if positive else 'low'}, "
                f"next_action={'send_calendar_link' if positive else 'add_nurture_sequence'}\n```"
            ),
        ],
        task_type="follow_up_scoring",
        reviewed=idx % 10 == 0,
    )


GENERATORS = {
    "lead_qualification": lead_qualification_trajectory,
    "email_personalisation": email_personalisation_trajectory,
    "marketing_intelligence": marketing_intelligence_trajectory,
    "ads_waste_detection": ads_waste_trajectory,
    "follow_up_scoring": follow_up_scoring_trajectory,
}
