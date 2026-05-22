"""SwarmRouter — route natural-language tasks to the right workflow."""

from __future__ import annotations

import logging
from typing import Any, List

from services.swarms.luminara_swarm_config import use_mock_swarm
from services.swarms.marketing_swarm import all_router_agents
from services.swarms.marketing_workflows import (
    generate_best_email_draft,
    run_lead_pipeline,
    run_strategy_swarm,
    run_weekly_intelligence_swarm,
)
from services.swarms.mock_swarm import mock_router_output
from services.swarms.models import SwarmResult

logger = logging.getLogger(__name__)


def _classify_task(task_description: str) -> str:
    t = task_description.lower()
    if any(k in t for k in ("cold email", "email for", "write email", "draft email")):
        return "mixture_of_agents"
    if any(k in t for k in ("strategy", "q1", "q2", "q3", "q4", "quarter", "roadmap")):
        return "hierarchical"
    if any(k in t for k in ("analyse", "analyze", "performance", "this week", "weekly")):
        return "concurrent"
    if any(k in t for k in ("find", "businesses", "leads", "melbourne", "pipeline")):
        return "sequential"
    return "concurrent"


def route_task(
    task_description: str,
    business_dna: Any,
    *,
    profile_id: str = "default",
    connector_data: dict | None = None,
    businesses: List[str] | None = None,
    lead: Any = None,
) -> SwarmResult:
    """Route task to Concurrent / MOA / Sequential / Hierarchical workflow."""
    workflow = _classify_task(task_description)

    if not use_mock_swarm():
        agents = all_router_agents()
        if agents:
            try:
                from swarms.structs import SwarmRouter

                router = SwarmRouter(agents=agents)
                hint = router.run(task=task_description)
                if hint and isinstance(hint, str):
                    workflow = _classify_task(hint) or workflow
            except Exception as exc:
                logger.debug("SwarmRouter.run skipped: %s", exc)

    mock_meta = mock_router_output(task_description)
    workflow = mock_meta.get("workflow_type", workflow)

    if workflow == "mixture_of_agents":
        from services.lead_gen.models import LeadCandidate

        lc = lead or LeadCandidate(
            business_name="Prospect Co",
            website="https://prospect.example",
            location="Melbourne VIC",
            industry="Services",
            fit_score=7.0,
            fit_reasoning=task_description,
        )
        out = generate_best_email_draft(lc, business_dna, profile_id)
        return SwarmResult(
            session_id="routed-moa",
            workflow_type="mixture_of_agents",
            output=out,
            agents_used=["drafters", "sales-coach"],
            raw=mock_meta,
        )

    if workflow == "sequential":
        biz = businesses or ["Example Cafe", "Harbour Dental"]
        out = run_lead_pipeline(biz, business_dna, profile_id)
        return SwarmResult(
            session_id="routed-seq",
            workflow_type="sequential",
            output=out,
            agents_used=["lead-gen", "sales-coach", "content"],
            raw=mock_meta,
        )

    if workflow == "hierarchical":
        out = run_strategy_swarm(task_description, business_dna, profile_id)
        return SwarmResult(
            session_id="routed-hier",
            workflow_type="hierarchical",
            output=out,
            agents_used=["marketing-manager"],
            raw=mock_meta,
        )

    out = run_weekly_intelligence_swarm(
        profile_id,
        connector_data or {"task": task_description},
    )
    return SwarmResult(
        session_id=out.session_id,
        workflow_type="concurrent",
        output=out.output,
        agents_used=out.agents_used,
        learnings_stored=out.learnings_stored,
        raw=mock_meta,
    )
