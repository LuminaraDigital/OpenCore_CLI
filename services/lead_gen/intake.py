"""Intake a user-supplied business (URL or name) into the lead pipeline."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from business_dna_schema.schema import BusinessDNA

from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.deep_research import enrich_deep_signals
from services.lead_gen.email_personaliser import ColdEmailPersonaliser
from services.lead_gen.gap_scoring import compute_dna_lead_gaps, gaps_to_prompt_block
from services.lead_gen.models import LeadCandidate
from services.lead_gen.research_web import crawl_website_signals, normalise_url

_RE_URL = re.compile(r"https?://[^\s\])>\"']+", re.I)


def extract_url(text: str) -> str:
    m = _RE_URL.search(text or "")
    return m.group(0).rstrip(".,)") if m else ""


def guess_name_from_url(url: str) -> str:
    host = urlparse(normalise_url(url)).netloc or ""
    host = host.lower().removeprefix("www.")
    base = host.split(".")[0] if host else "Business"
    return base.replace("-", " ").replace("_", " ").title()


def build_intake_candidate(
    *,
    website: str,
    business_name: str = "",
    location: str = "",
    industry: str = "",
) -> tuple[LeadCandidate, Dict[str, Any]]:
    """Crawl + deep enrich; return candidate + research dict for meta."""
    url = normalise_url(website)
    name = (business_name or "").strip() or guess_name_from_url(url)
    research = crawl_website_signals(url)
    cand = LeadCandidate(
        business_name=name,
        website=url,
        location=location or "",
        industry=industry or "",
        fit_score=7.0,
        fit_reasoning="User-supplied prospect — intake research.",
        trigger_events=[],
    )
    research = enrich_deep_signals(research, cand)
    if research.page_titles and not cand.business_name:
        cand.business_name = research.page_titles[0][:80]
    meta = {
        "location": location,
        "industry": industry,
        "fit_reasoning": research.striking_gap or cand.fit_reasoning,
        "triggers": [],
        "intake": True,
        "research": research.to_dict(),
    }
    if research.striking_gap:
        cand.fit_reasoning = research.striking_gap
        meta["triggers"] = ["intake_research_gap"]
    return cand, meta


def score_intake_fit(
    candidate: LeadCandidate,
    profile: BusinessDNA,
    research_dict: Dict[str, Any],
    brain: Optional[LuminaraBrainClient] = None,
) -> LeadCandidate:
    """Optional brain fit score when Ollama is up."""
    from services.lead_gen.prompts import ICP_FIT_SCORING_PROMPT

    client = brain or LuminaraBrainClient()
    try:
        from services.lead_gen.models import PersonalisationResearch

        allowed = {
            f.name for f in PersonalisationResearch.__dataclass_fields__.values()
        }
        pr = PersonalisationResearch(
            **{k: v for k, v in research_dict.items() if k in allowed}
        )
        gaps = compute_dna_lead_gaps(candidate, profile, pr)
        prompt = ICP_FIT_SCORING_PROMPT.format(
            icp_json=json.dumps(profile.icp.model_dump(), indent=2),
            candidate_json=json.dumps(
                {
                    "business_name": candidate.business_name,
                    "website": candidate.website,
                    "location": candidate.location,
                    "industry": candidate.industry,
                    "gaps": gaps_to_prompt_block(gaps),
                },
                indent=2,
            ),
        )
        data = client.complete_json(prompt)
        candidate.fit_score = float(data.get("fit_score") or candidate.fit_score)
        candidate.fit_reasoning = str(data.get("reasoning") or candidate.fit_reasoning)
        candidate.icp_match_factors = data.get("factors") or {}
    except Exception:
        pass
    return candidate
