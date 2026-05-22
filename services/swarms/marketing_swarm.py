"""Seven Luminara marketing agents backed by kyegomez/swarms."""

from __future__ import annotations

from functools import lru_cache
from typing import Dict, List, Optional

from agent.employees import Employee, get_employee_manager

from services.swarms.luminara_swarm_config import (
    apply_swarm_env,
    get_model_name,
    use_mock_swarm,
    workspace_dir,
)
from services.swarms.soul_manager import EMPLOYEE_NAMES, load_soul

# Email ensemble drafter souls
PAIN_POINT_EMAIL_SOUL = (
    "You write cold emails that lead with the prospect's pain point. "
    "Be specific, respectful, and under 120 words."
)
OPPORTUNITY_EMAIL_SOUL = (
    "You write cold emails that lead with a clear growth opportunity. "
    "Quantify upside where possible; under 120 words."
)
SOCIAL_PROOF_EMAIL_SOUL = (
    "You write cold emails that open with relevant social proof or a peer outcome. "
    "One proof point only; under 120 words."
)


def _build_agent(emp: Employee, *, extra_soul: str = ""):
    apply_swarm_env(emp.model or get_model_name())
    from swarms import Agent

    soul = load_soul(emp.name)
    if extra_soul:
        soul = f"{soul}\n\n{extra_soul}"
    return Agent(
        agent_name=emp.name.replace("-", " ").title(),
        agent_description=emp.role,
        system_prompt=soul,
        model_name=emp.model or get_model_name(),
        max_loops=3,
        verbose=True,
        workspace_dir=str(workspace_dir() / emp.name),
        llm_base_url=None,  # uses OPENAI_API_BASE env
        llm_api_key=None,
    )


@lru_cache(maxsize=1)
def get_employee_agents() -> Dict[str, object]:
    """Map employee slug → swarms Agent (cached)."""
    if use_mock_swarm():
        return {}

    employees = {e.name: e for e in get_employee_manager().load_employees()}
    agents: Dict[str, object] = {}
    for name in EMPLOYEE_NAMES:
        emp = employees.get(name)
        if emp:
            agents[name] = _build_agent(emp)
    return agents


def lead_gen_agent():
    return get_employee_agents().get("lead-gen-specialist")


def sales_coach_agent():
    return get_employee_agents().get("sales-coach")


def seo_agent():
    return get_employee_agents().get("seo-specialist")


def ads_agent():
    return get_employee_agents().get("ads-manager")


def analytics_agent():
    return get_employee_agents().get("analytics-analyst")


def content_agent():
    return get_employee_agents().get("content-strategist")


def marketing_manager_agent():
    return get_employee_agents().get("marketing-manager")


def build_email_drafters() -> List[object]:
    if use_mock_swarm():
        return []
    from swarms import Agent

    model = get_model_name()
    base = str(workspace_dir())
    return [
        Agent(
            agent_name="PainPoint-Drafter",
            agent_description="Pain-point cold email variant",
            system_prompt=PAIN_POINT_EMAIL_SOUL,
            model_name=model,
            max_loops=1,
            verbose=False,
            workspace_dir=f"{base}/drafter-pain",
        ),
        Agent(
            agent_name="Opportunity-Drafter",
            agent_description="Opportunity-led cold email variant",
            system_prompt=OPPORTUNITY_EMAIL_SOUL,
            model_name=model,
            max_loops=1,
            verbose=False,
            workspace_dir=f"{base}/drafter-opp",
        ),
        Agent(
            agent_name="SocialProof-Drafter",
            agent_description="Social-proof cold email variant",
            system_prompt=SOCIAL_PROOF_EMAIL_SOUL,
            model_name=model,
            max_loops=1,
            verbose=False,
            workspace_dir=f"{base}/drafter-proof",
        ),
    ]


def all_router_agents() -> List[object]:
    return [a for a in get_employee_agents().values() if a is not None]
