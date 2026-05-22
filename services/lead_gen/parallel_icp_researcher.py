"""Parallel ICP research via Claw Code (batch workloads)."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, Dict, List, Optional

from business_dna_schema.schema import BusinessDNA

from services import business_dna_service as dna_svc
from services.lead_gen.icp_researcher import ICPResearcher
from services.lead_gen.models import LeadCandidate
from services.runtimes.claw_runtime import ClawRuntime
from services.runtimes.claw_skill_adapter import port_bundled_luminara_skills

logger = logging.getLogger(__name__)


class ParallelICPResearcher:
    """
    Batch ICP research using parallel `claw` processes.
    Falls back to sequential ICPResearcher when claw is not installed.
    """

    def __init__(self, runtime: Optional[ClawRuntime] = None) -> None:
        self.runtime = runtime or ClawRuntime()
        self._fallback = ICPResearcher()

    def research_batch(
        self,
        profile_id: str,
        businesses: List[str],
        batch_size: int = 10,
        model: str = "luminara-brain-fast",
    ) -> List[LeadCandidate]:
        return asyncio.run(
            self.research_batch_async(profile_id, businesses, batch_size, model)
        )

    async def research_batch_async(
        self,
        profile_id: str,
        businesses: List[str],
        batch_size: int = 10,
        model: str = "luminara-brain-fast",
    ) -> List[LeadCandidate]:
        profile = dna_svc.load_profile(profile_id)
        port_bundled_luminara_skills()
        self.runtime.configure_ollama_endpoint(
            model=model.replace("ollama/", "") if "/" in model else model
        )

        if not self.runtime.detect():
            logger.info("claw not present — falling back to sequential ICPResearcher")
            return self._fallback_sequential(profile_id, businesses, batch_size)

        candidates: List[LeadCandidate] = []
        for i in range(0, len(businesses), batch_size):
            chunk = businesses[i : i + batch_size]
            prompts = [self._build_prompt(b, profile) for b in chunk]
            try:
                responses = await self.runtime.run_parallel(
                    prompts, model=model, max_workers=min(4, len(chunk))
                )
            except Exception as exc:
                logger.warning("claw parallel batch failed: %s", exc)
                for b in chunk:
                    candidates.extend(
                        self._fallback.research_matching_businesses(profile_id, 1)
                    )
                continue

            for biz, raw in zip(chunk, responses):
                parsed = self._parse_response(biz, raw, profile)
                if parsed and parsed.fit_score >= 4:
                    candidates.append(parsed)

        candidates.sort(key=lambda c: c.fit_score, reverse=True)
        return candidates

    def _build_prompt(self, business: str, profile: BusinessDNA) -> str:
        icp_json = json.dumps(profile.icp.model_dump(), ensure_ascii=False)
        return (
            f"Use skill luminara-icp-research. Research ICP fit for: {business}. "
            f"Business DNA ICP: {icp_json}. "
            "Return JSON only with keys: business_name, website, location, industry, "
            "fit_score (1-10), fit_reasoning, trigger_events (array), icp_match_factors (object)."
        )

    def _parse_response(
        self, business: str, raw: str, profile: BusinessDNA
    ) -> Optional[LeadCandidate]:
        try:
            data = json.loads(raw) if raw.strip().startswith("{") else {}
            if not data:
                data = json.loads(self.runtime._parse_prompt_output(raw))
        except json.JSONDecodeError:
            data = {"business_name": business, "fit_reasoning": raw[:500]}

        if not data.get("business_name"):
            data["business_name"] = business.split("/")[-1] or business

        raw_row = {
            "business_name": data.get("business_name", business),
            "website": data.get("website", business if business.startswith("http") else ""),
            "location": data.get("location", ""),
            "industry": data.get("industry", ""),
            "trigger_events": data.get("trigger_events", []),
            "size_signals": data.get("size_signals", ""),
            "google_maps_present": bool(data.get("google_maps_present")),
        }
        return self._fallback._score_candidate(raw_row, profile)

    def _fallback_sequential(
        self, profile_id: str, businesses: List[str], batch_size: int
    ) -> List[LeadCandidate]:
        del businesses
        return self._fallback.research_matching_businesses(profile_id, batch_size)

    @staticmethod
    def benchmark_sequential_vs_parallel(
        profile_id: str,
        businesses: List[str],
        runtime: Optional[ClawRuntime] = None,
    ) -> Dict[str, Any]:
        """Compare wall-clock time: Python ICPResearcher vs ParallelICPResearcher."""
        rt = runtime or ClawRuntime()
        seq = ICPResearcher()
        par = ParallelICPResearcher(runtime=rt)

        t0 = time.perf_counter()
        seq.research_matching_businesses(profile_id, min(len(businesses), 10))
        seq_sec = time.perf_counter() - t0

        t1 = time.perf_counter()
        par.research_batch(profile_id, businesses[:10], batch_size=10)
        par_sec = time.perf_counter() - t1

        speedup = round(seq_sec / par_sec, 2) if par_sec > 0 else 0.0
        return {
            "business_count": len(businesses[:10]),
            "sequential_seconds": round(seq_sec, 3),
            "parallel_seconds": round(par_sec, 3),
            "speedup_ratio": speedup,
            "claw_present": rt.detect(),
            "target_seconds_per_business_parallel": round(par_sec / max(len(businesses[:10]), 1), 3),
        }
