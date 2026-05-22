"""ICP-aligned business discovery and fit scoring."""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

from business_dna_schema.schema import BusinessDNA

from services import business_dna_service as dna_svc
from services.lead_gen.brain_client import LuminaraBrainClient
from services.lead_gen.fixtures.mock_candidates import MOCK_CANDIDATES
from services.lead_gen.models import LeadCandidate
from services.lead_gen.prompts import ICP_FIT_SCORING_PROMPT

logger = logging.getLogger(__name__)

EXISTING_CLIENT_NAMES = {"luminara digital", "luminara"}


class ICPResearcher:
    def __init__(self, brain: LuminaraBrainClient | None = None) -> None:
        self.brain = brain or LuminaraBrainClient()

    def research_matching_businesses(
        self, profile_id: str, batch_size: int = 20
    ) -> List[LeadCandidate]:
        profile = dna_svc.load_profile(profile_id)
        queries = self._build_search_queries(profile)
        raw_candidates = self._discover_candidates(profile, queries, batch_size * 2)
        scored: List[LeadCandidate] = []

        for raw in raw_candidates[: batch_size * 2]:
            candidate = self._score_candidate(raw, profile)
            if candidate.fit_score >= 4:
                scored.append(candidate)

        scored.sort(key=lambda c: c.fit_score, reverse=True)
        return scored[:batch_size]

    def _build_search_queries(self, profile: BusinessDNA) -> List[str]:
        icp = profile.icp
        geo = icp.geographic_focus or profile.identity.locations_served or ["Australia"]
        location = geo[0] if geo else profile.identity.primary_market
        size = icp.target_business_size or "small business"
        queries: List[str] = []

        for industry in (icp.target_industries or [profile.identity.industry])[:3]:
            queries.append(f"{industry} {location} {size}")
        for pain in (icp.pain_points or [])[:2]:
            queries.append(f"{pain} {location} business")
        default_industry = (icp.target_industries or ["business"])[0]
        for trigger in (icp.trigger_events or [])[:2]:
            queries.append(f"{trigger} {default_industry} {location}")

        return queries[:8]

    def _discover_candidates(
        self, profile: BusinessDNA, queries: List[str], limit: int
    ) -> List[Dict[str, Any]]:
        """Discovery: mock fixtures filtered by ICP industries (live search via agent skill)."""
        industries = {i.lower() for i in (profile.icp.target_industries or [])}
        out: List[Dict[str, Any]] = []
        for row in MOCK_CANDIDATES:
            if industries and row["industry"].lower() not in industries:
                continue
            out.append({**row, "search_queries_used": queries[:3]})
            if len(out) >= limit:
                break
        if len(out) < limit:
            for row in MOCK_CANDIDATES:
                if row not in out:
                    out.append({**row, "search_queries_used": queries[:3]})
                if len(out) >= limit:
                    break
        return out

    def _score_candidate(self, raw: Dict[str, Any], profile: BusinessDNA) -> LeadCandidate:
        prompt = ICP_FIT_SCORING_PROMPT.format(
            icp_json=json.dumps(profile.icp.model_dump(), indent=2),
            candidate_json=json.dumps(raw, indent=2),
        )
        try:
            data = self.brain.complete_json(prompt)
            fit = float(data.get("fit_score", 5))
            reasoning = data.get("reasoning", "")
            factors = data.get("factors", {})
        except Exception:
            fit, reasoning, factors = self._rubric_fallback(raw, profile)

        return LeadCandidate(
            business_name=raw["business_name"],
            website=raw.get("website", ""),
            phone=raw.get("phone"),
            location=raw.get("location", ""),
            industry=raw.get("industry", ""),
            fit_score=min(10.0, max(1.0, fit)),
            fit_reasoning=reasoning,
            google_maps_present=bool(raw.get("google_maps_present")),
            trigger_events=list(raw.get("trigger_events", [])),
            icp_match_factors=factors if isinstance(factors, dict) else {},
            size_signals=raw.get("size_signals", ""),
            raw_signals=raw,
        )

    def _rubric_fallback(
        self, raw: Dict[str, Any], profile: BusinessDNA
    ) -> tuple[float, str, Dict[str, bool]]:
        score = 5.0
        factors: Dict[str, bool] = {}
        name = raw.get("business_name", "").lower()

        industries = [i.lower() for i in (profile.icp.target_industries or [])]
        if raw.get("industry", "").lower() in industries:
            score += 3
            factors["industry_match"] = True
        else:
            factors["industry_match"] = False

        geo = profile.icp.geographic_focus or profile.identity.locations_served or []
        loc = raw.get("location", "").lower()
        if any(g.lower()[:3] in loc for g in geo):
            score += 2
            factors["location_match"] = True
        else:
            factors["location_match"] = False

        if raw.get("size_signals"):
            score += 2
            factors["size_match"] = True
        else:
            factors["size_match"] = False

        triggers = raw.get("trigger_events", [])
        if triggers and "redesigned" not in str(triggers).lower():
            score += 2
            factors["trigger_detected"] = True
        else:
            factors["trigger_detected"] = False

        if any("hiring" in t.lower() or "marketing" in t.lower() for t in triggers):
            score += 1
            factors["hiring_marketing"] = True
        else:
            factors["hiring_marketing"] = False

        if name in EXISTING_CLIENT_NAMES:
            score -= 3
            factors["is_existing_client"] = True
        else:
            factors["is_existing_client"] = False

        if any("redesigned" in t.lower() for t in triggers):
            score -= 2
            factors["recent_redesign"] = True
        else:
            factors["recent_redesign"] = False

        reasoning = (
            f"Scored {score:.0f}/10 via rubric: "
            f"industry={'yes' if factors.get('industry_match') else 'no'}, "
            f"triggers={len(triggers)}."
        )
        return min(10.0, max(1.0, score)), reasoning, factors
