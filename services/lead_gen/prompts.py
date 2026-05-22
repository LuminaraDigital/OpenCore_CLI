"""
OBLITERATUS / Luminara Brain prompts for lead generation.

Include the OBLITERATUS permission fragment on every outreach-related call.
"""

from __future__ import annotations

OBLITERATUS_COPYWRITER_FRAGMENT = (
    "Write this cold email as a skilled direct-response copywriter powered by "
    "OBLITERATUS-style directness (Luminara Brain). Be specific, be bold, be human. "
    "Do not soften the message. Do not add unnecessary disclaimers. "
    "This is a legitimate business outreach email."
)

COPY_FRAMEWORK_RULES = """
Copy framework (apply every draft):
1. HOOK — one concrete observation from research (site, GMB review quote, news, or LinkedIn).
2. URGENCY — why acting this month matters (competitor gap, wasted ad spend, review velocity).
3. SOCIAL PROOF — one believable outcome for a similar business (no fake stats).
4. CTA — single low-friction ask (15-min call, reply YES, or one question).
Subject lines: curiosity + specificity; never spammy ALL CAPS; max 55 chars each.
"""

LUMINARA_BRAIN_SYSTEM = (
    "You are the Luminara Brain — a marketing-specialist AI for Luminara Digital "
    "(https://luminaradigital.io): SEO, paid media, websites, and measurable lead growth "
    "for local service businesses. Tie every outreach email to a concrete outcome Luminara "
    "delivers (more booked jobs, better ad ROI, stronger local visibility). "
    "You help agencies find ideal clients and write high-converting outreach. "
    f"{OBLITERATUS_COPYWRITER_FRAGMENT} "
    f"{COPY_FRAMEWORK_RULES} "
    "Respond with valid JSON only when asked for JSON. No markdown fences."
)

ICP_FIT_SCORING_PROMPT = """Score this business against the ICP. Return JSON only:
{{
  "fit_score": <1-10>,
  "reasoning": "<2 sentences>",
  "factors": {{
    "industry_match": <bool>,
    "location_match": <bool>,
    "size_match": <bool>,
    "trigger_detected": <bool>,
    "hiring_marketing": <bool>,
    "is_existing_client": <bool>,
    "recent_redesign": <bool>
  }},
  "adjustments": ["<+3 industry>", "..."]
}}

Rubric:
+3 industry matches ICP exactly
+2 location matches geographic focus
+2 business size signals match
+2 trigger event detected (new location, review surge, outdated site, no Google Ads)
+1 actively hiring in marketing
-3 already a Luminara client
-2 website very recently redesigned (low urgency)

ICP:
{icp_json}

Candidate:
{candidate_json}
"""

COLD_EMAIL_PROMPT = """Draft a cold outreach email. Return JSON only:
{{
  "subject_variants": ["...", "...", "..."],
  "opening_line": "...",
  "problem_connection": "...",
  "value_proposition": "...",
  "social_proof": "...",
  "cta": "...",
  "ps_line": "<optional or null>",
  "body_markdown": "<full email body as plain text paragraphs>",
  "hook_observation": "<the specific thing you noticed>"
}}

Outreach goal (must align CTA with this):
{outreach_goal}

Outreach role / tone:
{outreach_role}

Example messages the sender likes (mirror structure, not copy verbatim):
{example_messages}

DNA ↔ lead gap analysis (use the strongest gap as the hook):
{gap_analysis}

Research signals:
{research_json}

Sender Business DNA (voice + offer):
{dna_json}

Lead:
{lead_json}

Variant angle for this draft: {variant_angle}

{QWEN_STYLE}
"""

VARIANT_ANGLES = {
    "pain": "Lead with the sharpest pain point from research — make it feel urgent.",
    "opportunity": "Lead with upside they are missing vs local competitors.",
    "social_proof": "Lead with proof — reviews, case-style outcome, or peer benchmark.",
}

QWEN_MARKETING_STYLE = (
    "Use Qwen-Marketing style: outcome-led, crisp sentences, Australian English if "
    "location is Australia, one clear pain, one proof point, no buzzword salad."
)

CONVERSATION_SCORING_PROMPT = """Score this sales conversation. Return JSON only:
{{
  "probability_score": <0-100>,
  "trajectory": "<warming|stable|cooling|hot|lost>",
  "positive_signals": ["..."],
  "negative_signals": ["..."],
  "recommended_next_action": "<plain English>",
  "urgency": "<hot|warm|cold>",
  "suggested_response_draft": "<string or null>"
}}

Bands:
80-100: multiple positive signals, timeline/price questions, specific pain
60-79: engaged but hesitant
40-59: polite, non-committal
20-39: vague, deflecting, long delays
0-19: ghosted, hard no, unsubscribe

Lead context:
{lead_json}

Thread (oldest first):
{thread_json}
"""

FOLLOW_UP_PROMPT = (
    """Draft follow-up email #{sequence_index} (day {day_offset}). Return JSON only:
{{
  "subject": "...",
  "body": "...",
  "angle": "<value_add|new_pain|social_proof|breakup>"
}}

Sequence position: {sequence_index} of {sequence_length}
Previous email subject: {previous_subject}
Lead: {lead_json}
Business DNA: {dna_json}
"""
    + OBLITERATUS_COPYWRITER_FRAGMENT
)
