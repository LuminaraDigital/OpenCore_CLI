"""Paperclip-style goal alignment — mission → project → agent → task."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def build_goal_stack(
    profile_id: str,
    *,
    task_label: str = "",
    project_label: Optional[str] = None,
    agent_role: str = "marketing operations",
) -> Dict[str, Any]:
    mission = "Grow Luminara Digital client outcomes with measurable pipeline and ROI."
    project = project_label or "Lead generation & outreach"
    try:
        from services import business_dna_service as dna_svc

        profile = dna_svc.load_profile(profile_id)
        if profile and profile.goals.primary_goal:
            mission = (
                f"{profile.goals.primary_goal}"
                + (
                    f" — target {profile.goals.monthly_lead_target} leads/mo"
                    if profile.goals.monthly_lead_target
                    else ""
                )
            )
        if profile and getattr(profile, "identity", None):
            bn = profile.identity.business_name
            if bn:
                project = f"{bn}: {project}"
    except Exception:
        pass

    stack = [
        {"level": "company_mission", "label": "Company mission", "text": mission},
        {"level": "project_goal", "label": "Project goal", "text": project},
        {"level": "agent_goal", "label": "Agent goal", "text": agent_role},
        {
            "level": "task",
            "label": "Current task",
            "text": task_label or "Assist the operator with the next highest-impact action.",
        },
    ]
    return {"profile_id": profile_id, "stack": stack}


def format_goal_context(
    profile_id: str,
    *,
    task_label: str = "",
    project_label: Optional[str] = None,
    agent_role: str = "Luminara copilot",
) -> str:
    """Markdown block for system prompts (Paperclip goal ancestry)."""
    data = build_goal_stack(
        profile_id,
        task_label=task_label,
        project_label=project_label,
        agent_role=agent_role,
    )
    lines = [
        "## Goal alignment (why this work matters)",
        "Every action should trace to the company mission. Use skills under "
        "`skills/` (especially `luminara-agency`, `luminara-outreach-ops`, "
        "`opencore-employees`) to discover procedures — do not guess.",
        "",
    ]
    icons = {
        "company_mission": "◎",
        "project_goal": "◉",
        "agent_goal": "○",
        "task": "•",
    }
    for row in data["stack"]:
        icon = icons.get(row["level"], "·")
        lines.append(f"{icon} **{row['label']}** — {row['text']}")
    lines.append("")
    lines.append(
        "_Discover context via Luminara Digital SKILLS.md index and load the "
        "skill that matches the task before acting._"
    )
    return "\n".join(lines)


def infer_project_from_message(message: str) -> Optional[str]:
    low = (message or "").lower()
    if any(w in low for w in ("sequence", "follow-up", "followup", "outreach", "cold")):
        return "Outreach sequences & deliverability"
    if any(w in low for w in ("ads", "google ads", "meta", "roas", "cpl")):
        return "Paid acquisition performance"
    if any(w in low for w in ("seo", "search console", "ranking")):
        return "Organic search & visibility"
    if any(w in low for w in ("report", "weekly", "analytics", "ga4")):
        return "Marketing intelligence reporting"
    return None
