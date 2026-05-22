"""Four Luminara marketing swarm workflows."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from services.lead_gen.models import EmailDraft, LeadCandidate
from services.marketing_intelligence.models import WeeklyReport
from services.swarms.compounding_memory import (
    extract_and_store_learnings,
    retrieve_relevant_learnings,
)
from services.swarms.luminara_swarm_config import use_mock_swarm
from services.swarms.marketing_swarm import (
    ads_agent,
    analytics_agent,
    build_email_drafters,
    content_agent,
    lead_gen_agent,
    marketing_manager_agent,
    sales_coach_agent,
    seo_agent,
)
from services.swarms.mock_swarm import (
    mock_email_ensemble,
    mock_lead_pipeline,
    mock_strategy,
    mock_weekly_report,
)
from services.swarms.models import (
    EmailEnsembleResult,
    MarketingStrategy,
    SwarmResult,
)
from services.swarms import swarm_state

logger = logging.getLogger(__name__)


def _flagship_offer(business_dna: Any) -> str:
    if business_dna is None:
        return "growth marketing"
    svc = getattr(business_dna, "services", None)
    if svc is not None:
        return getattr(svc, "flagship_offer", None) or "growth marketing"
    return getattr(business_dna, "flagship_offer", None) or "growth marketing"


def _inject_learnings(task: str, profile_id: str) -> str:
    learnings = retrieve_relevant_learnings(task, profile_id)
    if not learnings:
        return task
    block = "\n".join(f"- {l}" for l in learnings)
    return f"{task}\n\n## Prior team learnings\n{block}"


def _run_swarm(workflow, task: str) -> Any:
    if hasattr(workflow, "run"):
        return workflow.run(task=task)
    return workflow(task)


def aggregate_findings(
    results: Any,
    manager,
    profile_id: str,
    connector_data: dict,
) -> WeeklyReport:
    """Marketing manager synthesises parallel specialist outputs."""
    if use_mock_swarm() or manager is None:
        return mock_weekly_report(profile_id, connector_data)

    synthesis_task = (
        "Synthesise these specialist findings into a unified weekly marketing report "
        "with summary, highlights, risks, and recommended actions:\n"
        f"{results}"
    )
    try:
        out = manager.run(synthesis_task) if hasattr(manager, "run") else str(results)
    except Exception as exc:
        logger.warning("Manager synthesis failed: %s", exc)
        out = str(results)
    from datetime import date

    return WeeklyReport(
        profile_id=profile_id,
        week_ending=date.today(),
        markdown=str(out),
        findings=[],
        actions=[],
        anomalies=[],
        drafts=[],
    )


def run_weekly_intelligence_swarm(
    profile_id: str,
    connector_data: dict,
) -> SwarmResult:
    """ConcurrentWorkflow: analytics + ads + SEO in parallel."""
    agents = [analytics_agent(), ads_agent(), seo_agent()]
    names = ["analytics-analyst", "ads-manager", "seo-specialist"]
    session_id = swarm_state.start_session("concurrent", names, total_steps=4)
    task = _inject_learnings(
        f"Analyse this week's marketing data and produce specialist findings: {connector_data}",
        profile_id,
    )

    if use_mock_swarm() or not all(agents):
        swarm_state.update_step("Parallel analysis (mock)", 3)
        report = mock_weekly_report(profile_id, connector_data)
        swarm_state.end_session()
        result = SwarmResult(
            session_id=session_id,
            workflow_type="concurrent",
            output=report,
            agents_used=names,
        )
        result.learnings_stored = extract_and_store_learnings(result, profile_id)
        swarm_state.add_learnings(result.learnings_stored)
        return result

    from swarms.structs import ConcurrentWorkflow

    swarm_state.update_step("Running parallel analysis", 1)
    for n in names:
        swarm_state.set_agent_status(n, "thinking")
    swarm = ConcurrentWorkflow(agents=agents, max_loops=1)
    try:
        raw = _run_swarm(swarm, task)
    finally:
        for n in names:
            swarm_state.set_agent_status(n, "done")

    swarm_state.update_step("Director synthesis", 3)
    mgr = marketing_manager_agent()
    report = aggregate_findings(raw, mgr, profile_id, connector_data)
    swarm_state.end_session()
    result = SwarmResult(
        session_id=session_id,
        workflow_type="concurrent",
        output=report,
        agents_used=names + ["marketing-manager"],
        raw={"parallel": str(raw)[:8000]},
    )
    result.learnings_stored = extract_and_store_learnings(result, profile_id)
    swarm_state.add_learnings(result.learnings_stored)
    return result


def generate_best_email_draft(
    lead: LeadCandidate,
    business_dna: Any,
    profile_id: str = "default",
) -> EmailEnsembleResult:
    """MixtureOfAgents: three drafters + sales-coach aggregator."""
    flagship = _flagship_offer(business_dna)
    session_id = swarm_state.start_session(
        "mixture_of_agents",
        ["PainPoint-Drafter", "Opportunity-Drafter", "SocialProof-Drafter", "sales-coach"],
        total_steps=4,
    )

    if use_mock_swarm():
        swarm_state.update_step("Generating variants (mock)", 2)
        ensemble = mock_email_ensemble(lead, str(flagship))
        swarm_state.end_session()
        sr = SwarmResult(
            session_id=session_id,
            workflow_type="mixture_of_agents",
            output=ensemble,
            agents_used=["drafters", "sales-coach"],
        )
        sr.learnings_stored = extract_and_store_learnings(sr, profile_id, target_employee="sales-coach")
        swarm_state.add_learnings(sr.learnings_stored)
        return ensemble

    from swarms.structs import MixtureOfAgents

    drafters = build_email_drafters()
    aggregator = sales_coach_agent()
    if not drafters or aggregator is None:
        return mock_email_ensemble(lead, str(flagship))

    task = _inject_learnings(
        f"Write a personalised cold email for: {lead.fit_reasoning}. "
        f"Business context: {flagship}",
        profile_id,
    )
    moa = MixtureOfAgents(
        agents=drafters,
        aggregator_agent=aggregator,
        aggregator_system_prompt=(
            "Select the cold email variant most likely to generate a reply. "
            "Explain your choice. Return the winning subject and body."
        ),
        layers=1,
        max_loops=1,
    )
    swarm_state.update_step("Ensemble drafting", 2)
    raw = _run_swarm(moa, task)
    swarm_state.end_session()

    ensemble = _parse_moa_output(raw, lead)
    sr = SwarmResult(
        session_id=session_id,
        workflow_type="mixture_of_agents",
        output=ensemble,
        agents_used=["pain", "opportunity", "social-proof", "sales-coach"],
        raw={"moa": str(raw)[:8000]},
    )
    sr.learnings_stored = extract_and_store_learnings(sr, profile_id, target_employee="sales-coach")
    swarm_state.add_learnings(sr.learnings_stored)
    return ensemble


def _parse_moa_output(raw: Any, lead: LeadCandidate) -> EmailEnsembleResult:
    text = str(raw)
    mock = mock_email_ensemble(lead, "offer")
    mock.aggregator_reasoning = text[:2000] if text else mock.aggregator_reasoning
    if len(text) > 100:
        mock.selected = EmailDraft(
            subject=f"Re: {lead.company_name or 'your business'}",
            body=text[:1500],
            angle="ensemble-selected",
        )
    return mock


def run_lead_pipeline(
    businesses: List[str],
    business_dna: Any,
    profile_id: str = "default",
) -> List[LeadCandidate]:
    """SequentialWorkflow: research → score → draft."""
    session_id = swarm_state.start_session(
        "sequential",
        ["lead-gen-specialist", "sales-coach", "content-strategist"],
        total_steps=3,
    )
    task = _inject_learnings(
        f"Process these businesses through lead qualification: {businesses}. "
        f"DNA: {_flagship_offer(business_dna)}",
        profile_id,
    )

    if use_mock_swarm():
        swarm_state.update_step("Pipeline (mock)", 3)
        leads = mock_lead_pipeline(businesses)
        swarm_state.end_session()
        sr = SwarmResult(
            session_id=session_id,
            workflow_type="sequential",
            output=leads,
            agents_used=["lead-gen-specialist", "sales-coach", "content-strategist"],
        )
        sr.learnings_stored = extract_and_store_learnings(sr, profile_id)
        return leads

    from swarms.structs import SequentialWorkflow

    agents = [lead_gen_agent(), sales_coach_agent(), content_agent()]
    if not all(agents):
        return mock_lead_pipeline(businesses)

    pipeline = SequentialWorkflow(agents=agents, max_loops=1)
    swarm_state.update_step("Sequential pipeline", 2)
    raw = _run_swarm(pipeline, task)
    swarm_state.end_session()
    leads = parse_pipeline_results(raw, businesses)
    sr = SwarmResult(
        session_id=session_id,
        workflow_type="sequential",
        output=leads,
        agents_used=["lead-gen-specialist", "sales-coach", "content-strategist"],
    )
    sr.learnings_stored = extract_and_store_learnings(sr, profile_id)
    swarm_state.add_learnings(sr.learnings_stored)
    return leads


def parse_pipeline_results(raw: Any, businesses: List[str]) -> List[LeadCandidate]:
    if isinstance(raw, list) and raw and isinstance(raw[0], LeadCandidate):
        return raw
    return mock_lead_pipeline(businesses)


def run_strategy_swarm(
    objective: str,
    business_dna: Any,
    profile_id: str = "default",
) -> MarketingStrategy:
    """HierarchicalSwarm: marketing-manager directs specialists."""
    session_id = swarm_state.start_session(
        "hierarchical",
        ["marketing-manager", "seo-specialist", "ads-manager", "content-strategist", "lead-gen-specialist"],
        total_steps=5,
    )
    task = _inject_learnings(
        f"{objective}\nBusiness: {_flagship_offer(business_dna)}",
        profile_id,
    )

    if use_mock_swarm():
        swarm_state.update_step("Strategy swarm (mock)", 5)
        strat = mock_strategy(objective)
        swarm_state.end_session()
        sr = SwarmResult(
            session_id=session_id,
            workflow_type="hierarchical",
            output=strat,
            agents_used=["marketing-manager"],
        )
        sr.learnings_stored = extract_and_store_learnings(sr, profile_id)
        swarm_state.add_learnings(sr.learnings_stored)
        return strat

    from swarms.structs import HierarchicalSwarm

    workers = [seo_agent(), ads_agent(), content_agent(), lead_gen_agent()]
    director = marketing_manager_agent()
    if not director or not all(workers):
        return mock_strategy(objective)

    swarm = HierarchicalSwarm(
        name="Luminara-Strategy-Swarm",
        description="Full-stack marketing strategy",
        agents=workers,
        director=director,
        max_loops=2,
        verbose=True,
    )
    swarm_state.update_step("Hierarchical strategy", 3)
    raw = _run_swarm(swarm, task)
    swarm_state.end_session()
    strat = MarketingStrategy(
        objective=objective,
        markdown=str(raw),
        raw=str(raw),
    )
    sr = SwarmResult(
        session_id=session_id,
        workflow_type="hierarchical",
        output=strat,
        agents_used=["marketing-manager", "seo", "ads", "content", "lead-gen"],
    )
    sr.learnings_stored = extract_and_store_learnings(sr, profile_id)
    swarm_state.add_learnings(sr.learnings_stored)
    return strat
