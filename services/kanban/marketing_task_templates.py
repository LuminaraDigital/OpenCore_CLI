"""Pre-built Luminara marketing kanban task graphs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from services.kanban.kanban_db import KanbanDB
from services.kanban.luminara_config import workspace_for

GA4_ANALYSIS_PROMPT = (
    "Pull GA4 for the week: sessions, conversions, top landing pages, and channel mix. "
    "Write markdown to the tenant reports folder."
)
ADS_AUDIT_PROMPT = (
    "Audit Google Ads for wasted spend, negative keywords, and budget pacing. "
    "Flag anything over 15% CPA vs target."
)
GSC_REVIEW_PROMPT = (
    "Review Search Console: clicks, impressions, CTR changes, and indexing issues."
)
SYNTHESIS_PROMPT = (
    "Synthesise GA4, Ads, and GSC outputs into one weekly intelligence brief for the client."
)
ICP_RESEARCH_PROMPT = "Research ICP-fit businesses; output scored candidate list with sources."
SCORE_PROMPT = "Score and rank leads from the research batch using sales-coach rubric."
DRAFT_EMAIL_PROMPT = "Draft personalised cold emails for top-ranked leads."
SEQUENCE_PROMPT = "Generate 3-touch follow-up sequence for approved drafts."


@dataclass
class TaskCreate:
    title: str
    assignee: str
    tenant: Optional[str] = None
    workspace_kind: str = "dir"
    workspace_path: str = ""
    priority: int = 1
    body: str = ""
    parent_ids: List[str] = field(default_factory=list)
    task_type: Optional[str] = None
    task_id: Optional[str] = None


def _ws(profile_id: str, task_type: str) -> tuple[str, str]:
    kind, path = workspace_for(profile_id, task_type)
    return kind, path


def weekly_intelligence_task(profile_id: str, week: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "weekly_intel")
    return [
        TaskCreate(
            title=f"GA4 analysis — {week}",
            assignee="analytics-analyst",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            priority=1,
            body=GA4_ANALYSIS_PROMPT,
            task_type="weekly_intel",
        ),
        TaskCreate(
            title=f"Ads waste audit — {week}",
            assignee="ads-manager",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            priority=1,
            body=ADS_AUDIT_PROMPT,
            task_type="ads_optim",
        ),
        TaskCreate(
            title=f"Search Console review — {week}",
            assignee="seo-specialist",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            priority=1,
            body=GSC_REVIEW_PROMPT,
            task_type="seo_audit",
        ),
        TaskCreate(
            title=f"Weekly intelligence synthesis — {week}",
            assignee="marketing-manager",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            priority=1,
            body=SYNTHESIS_PROMPT,
            task_type="synthesis",
        ),
    ]


def lead_gen_sprint(profile_id: str, batch_size: int = 20) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "lead_research")
    return [
        TaskCreate(
            title=f"ICP research batch {batch_size}",
            assignee="lead-gen-specialist",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            body=ICP_RESEARCH_PROMPT,
            task_type="lead_research",
        ),
        TaskCreate(
            title="Score and rank leads",
            assignee="sales-coach",
            tenant=profile_id,
            workspace_kind=kind,
            workspace_path=path,
            body=SCORE_PROMPT,
            task_type="scoring",
        ),
        TaskCreate(
            title="Draft personalised emails",
            assignee="content-strategist",
            tenant=profile_id,
            workspace_kind=_ws(profile_id, "email_draft")[0],
            workspace_path=_ws(profile_id, "email_draft")[1],
            body=DRAFT_EMAIL_PROMPT,
            task_type="email_draft",
        ),
        TaskCreate(
            title="Generate follow-up sequences",
            assignee="lead-gen-specialist",
            tenant=profile_id,
            workspace_kind=_ws(profile_id, "email_draft")[0],
            workspace_path=_ws(profile_id, "email_draft")[1],
            body=SEQUENCE_PROMPT,
            task_type="outreach",
        ),
    ]


def seo_audit_sprint(profile_id: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "seo_audit")
    return [
        TaskCreate(title="Technical SEO crawl", assignee="seo-specialist", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, body="Run technical audit.", task_type="seo_audit"),
        TaskCreate(title="AEO / GEO content gaps", assignee="seo-specialist", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, body="Map AI-search gaps.", task_type="seo_audit"),
        TaskCreate(title="SEO remediation plan", assignee="marketing-manager", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, body="Prioritised fix list.", task_type="synthesis"),
    ]


def content_calendar_sprint(profile_id: str, month: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "content_calendar")
    return [
        TaskCreate(title=f"Content themes — {month}", assignee="content-strategist", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, task_type="content_calendar"),
        TaskCreate(title=f"Channel calendar — {month}", assignee="marketing-manager", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, task_type="content_calendar"),
    ]


def ads_optimisation_sprint(profile_id: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "ads_optim")
    return [
        TaskCreate(title="Campaign structure review", assignee="ads-manager", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, task_type="ads_optim"),
        TaskCreate(title="Budget reallocation proposal", assignee="ads-manager", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, task_type="ads_optim"),
        TaskCreate(title="Ads changes approval pack", assignee="marketing-manager", tenant=profile_id,
                   workspace_kind=kind, workspace_path=path, task_type="synthesis"),
    ]


def client_onboarding_sprint(profile_id: str, client_name: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "onboarding")
    return [
        TaskCreate(title=f"Onboarding kickoff — {client_name}", assignee="marketing-manager",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="onboarding"),
        TaskCreate(title="Business DNA capture", assignee="lead-gen-specialist",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="onboarding"),
        TaskCreate(title="Connector + tracking setup checklist", assignee="analytics-analyst",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="onboarding"),
    ]


def monthly_report_sprint(profile_id: str, month: str) -> List[TaskCreate]:
    kind, path = _ws(profile_id, "monthly_report")
    return [
        TaskCreate(title=f"Monthly analytics rollup — {month}", assignee="analytics-analyst",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="monthly_report"),
        TaskCreate(title=f"Monthly ads summary — {month}", assignee="ads-manager",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="monthly_report"),
        TaskCreate(title=f"Executive monthly report — {month}", assignee="marketing-manager",
                   tenant=profile_id, workspace_kind=kind, workspace_path=path, task_type="monthly_report"),
    ]


TEMPLATES = {
    "weekly_intelligence": weekly_intelligence_task,
    "lead_gen_sprint": lead_gen_sprint,
    "seo_audit": seo_audit_sprint,
    "content_calendar": content_calendar_sprint,
    "ads_optimisation": ads_optimisation_sprint,
    "client_onboarding": client_onboarding_sprint,
    "monthly_report": monthly_report_sprint,
}


def _build_spec(template_name: str, profile_id: str, kwargs: Dict[str, Any]) -> List[TaskCreate]:
    if template_name == "weekly_intelligence":
        return weekly_intelligence_task(profile_id, kwargs.get("week", "this week"))
    if template_name == "lead_gen_sprint":
        return lead_gen_sprint(profile_id, int(kwargs.get("batch_size", 20)))
    if template_name == "content_calendar":
        return content_calendar_sprint(profile_id, kwargs.get("month", "upcoming"))
    if template_name == "client_onboarding":
        return client_onboarding_sprint(
            profile_id, kwargs.get("client_name", profile_id)
        )
    if template_name == "monthly_report":
        return monthly_report_sprint(profile_id, kwargs.get("month", "this month"))
    fn = TEMPLATES.get(template_name)
    if not fn:
        return []
    return fn(profile_id)


def instantiate_template(
    template_name: str,
    profile_id: str,
    board: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Create all tasks for a template with correct parent links."""
    if template_name not in TEMPLATES:
        return {"error": f"unknown template: {template_name}"}
    spec = _build_spec(template_name, profile_id, kwargs)
    if not spec:
        return {"error": f"unknown template: {template_name}"}
    db = KanbanDB(board)
    created_ids: List[str] = []

    # Weekly intel: first 3 parallel, synthesis depends on them
    if template_name == "weekly_intelligence":
        parallel_ids = []
        for t in spec[:3]:
            tid = db.create_task(
                title=t.title, body=t.body, assignee=t.assignee, priority=t.priority,
                tenant=t.tenant, workspace_kind=t.workspace_kind, workspace_path=t.workspace_path,
            )
            parallel_ids.append(tid)
            created_ids.append(tid)
        syn = spec[3]
        syn_id = db.create_task(
            title=syn.title, body=syn.body, assignee=syn.assignee, priority=syn.priority,
            tenant=syn.tenant, workspace_kind=syn.workspace_kind, workspace_path=syn.workspace_path,
            parent_ids=parallel_ids,
        )
        created_ids.append(syn_id)
        return {"template": template_name, "task_ids": created_ids, "graph": "parallel+sync"}

    # Sequential pipelines: chain parent_ids
    prev_id: Optional[str] = None
    for t in spec:
        parents = [prev_id] if prev_id else []
        tid = db.create_task(
            title=t.title, body=t.body, assignee=t.assignee, priority=t.priority,
            tenant=t.tenant, workspace_kind=t.workspace_kind, workspace_path=t.workspace_path,
            parent_ids=parents,
        )
        created_ids.append(tid)
        prev_id = tid

    # SEO / content: link last to previous
    if template_name in ("seo_audit", "content_calendar", "ads_optimisation", "client_onboarding", "monthly_report"):
        if len(created_ids) > 1:
            for i in range(1, len(created_ids)):
                db.link_tasks(created_ids[i - 1], created_ids[i])

    return {"template": template_name, "task_ids": created_ids}
