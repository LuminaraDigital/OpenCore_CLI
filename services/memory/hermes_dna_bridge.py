"""Write Business DNA into Luminara / OpenCore agent memory files."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from business_dna_schema.schema import BusinessDNA
from hermes_constants import get_hermes_home

DEFAULT_AGENT = "marketing-manager"


def memory_file_path(
    profile_id: str,
    *,
    agent_name: str = DEFAULT_AGENT,
    home: Optional[Path] = None,
) -> Path:
    """Path to ``business_dna_{profile_id}.md`` under the agent memories folder."""
    root = home or get_hermes_home()
    safe_id = profile_id.strip().replace("/", "_").replace("\\", "_")
    return root / "agents" / agent_name / "memories" / f"business_dna_{safe_id}.md"


def render_business_dna_markdown(profile: BusinessDNA) -> str:
    """Markdown memory document the agent can read naturally."""
    idn = profile.identity
    svc = profile.services
    icp = profile.icp
    voice = profile.brand_voice
    goals = profile.goals
    approval = profile.approval
    tools = profile.connected_tools

    lines = [
        f"# Business DNA — {idn.business_name}",
        "",
        f"_Profile ID: `{profile.profile_id}` · Updated: {profile.updated_at.isoformat()}_",
        "",
        "> Use this file as the single source of truth for personalisation, outreach, ads, and reporting.",
        "",
        "## Identity",
        f"- **Business:** {idn.business_name}",
        f"- **Website:** {idn.website}",
        f"- **Industry:** {idn.industry} ({idn.business_type})",
        f"- **Market:** {idn.primary_market}",
        f"- **Locations served:** {', '.join(idn.locations_served) or '—'}",
        "",
        "## Services & flagship offer",
        f"- **Core services:** {', '.join(svc.core_services) or '—'}",
        f"- **Flagship offer:** {svc.flagship_offer or '—'}",
        f"- **Price range:** {svc.price_range or '—'}",
        f"- **USP:** {svc.unique_selling_point or '—'}",
        "",
        "## Ideal client profile (ICP)",
        f"- **Industries:** {', '.join(icp.target_industries) or '—'}",
        f"- **Company size:** {icp.target_business_size or '—'}",
        f"- **Buyer roles:** {', '.join(icp.target_roles) or '—'}",
        "- **Pain points:**",
        *([f"  - {p}" for p in icp.pain_points] or ["  - —"]),
        "- **Trigger events:**",
        *([f"  - {t}" for t in icp.trigger_events] or ["  - —"]),
        f"- **Geographic focus:** {', '.join(icp.geographic_focus) or '—'}",
        "",
        "## Brand voice",
        f"- **Tone:** {voice.tone}",
        f"- **Personality:** {', '.join(voice.personality_words) or '—'}",
        f"- **Avoid:** {', '.join(voice.avoid_words) or '—'}",
        f"- **Tagline:** {voice.sample_tagline or '—'}",
        "",
        "## Goals & KPIs",
        f"- **Primary goal:** {goals.primary_goal}",
        f"- **Monthly lead target:** {goals.monthly_lead_target or '—'}",
        f"- **Target CPL (AUD):** {goals.target_cpl or '—'}",
        f"- **Target ROAS:** {goals.target_roas or '—'}",
        f"- **Key conversion:** {goals.key_conversion_event}",
        "",
        "## Approval rules",
        f"- Auto-approve reports: **{'yes' if approval.auto_approve_reports else 'no'}**",
        f"- Require approval for emails: **{'yes' if approval.require_approval_for_emails else 'no'}**",
        f"- Require approval for ad changes: **{'yes' if approval.require_approval_for_ad_changes else 'no'}**",
        f"- Require approval for content publish: **{'yes' if approval.require_approval_for_content_publish else 'no'}**",
        f"- **Approval contacts:** {', '.join(approval.approval_contacts) or '—'}",
        "",
        "## Connected tools",
        f"- GA4: `{tools.ga4_property_id or '—'}`",
        f"- Google Ads: `{tools.google_ads_customer_id or '—'}`",
        f"- Search Console: `{tools.search_console_property or '—'}`",
        f"- Email platform: {tools.email_platform or '—'}",
        f"- CRM: {tools.crm or '—'}",
    ]

    if profile.luminara_notes:
        lines.extend(["", "## Luminara agent notes", *[f"- {n}" for n in profile.luminara_notes]])

    lines.append("")
    return "\n".join(lines)


def write_business_dna_memory(
    profile: BusinessDNA,
    *,
    agent_name: str = DEFAULT_AGENT,
    home: Optional[Path] = None,
) -> Path:
    """Persist Business DNA markdown under ``~/.luminara/agents/<agent>/memories/``."""
    path = memory_file_path(profile.profile_id, agent_name=agent_name, home=home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_business_dna_markdown(profile), encoding="utf-8")
    return path
