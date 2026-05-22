"""Business DNA profile service — CRUD and agent-facing exports."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Optional

from business_dna_schema.schema import BusinessDNA
from hermes_constants import get_hermes_home


def _profiles_dir(home: Optional[Path] = None) -> Path:
    root = home or get_hermes_home()
    path = root / "business_dna"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _profile_path(profile_id: str, home: Optional[Path] = None) -> Path:
    safe = profile_id.strip()
    if not safe or "/" in safe or "\\" in safe:
        raise ValueError(f"Invalid profile_id: {profile_id!r}")
    return _profiles_dir(home) / f"{safe}.json"


def create_profile(data: dict, *, home: Optional[Path] = None) -> BusinessDNA:
    """Create and persist a new Business DNA profile."""
    profile = BusinessDNA.from_flat_dict(data)
    profile.touch()
    path = _profile_path(profile.profile_id, home)
    path.write_text(
        json.dumps(profile.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return profile


def load_profile(profile_id: str, *, home: Optional[Path] = None) -> BusinessDNA:
    """Load a profile by ID."""
    path = _profile_path(profile_id, home)
    if not path.is_file():
        raise FileNotFoundError(f"Business DNA profile not found: {profile_id}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return BusinessDNA.model_validate(raw)


def update_profile(
    profile_id: str,
    updates: dict,
    *,
    home: Optional[Path] = None,
) -> BusinessDNA:
    """Merge *updates* (flat or nested) into an existing profile."""
    profile = load_profile(profile_id, home=home)
    current = profile.model_dump(mode="python")
    merged = _deep_merge(current, _normalize_updates(updates, current))
    profile = BusinessDNA.model_validate(merged)
    profile.touch()
    path = _profile_path(profile_id, home)
    path.write_text(
        json.dumps(profile.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return profile


def list_profiles(*, home: Optional[Path] = None) -> List[BusinessDNA]:
    """Return all stored profiles, newest first."""
    directory = _profiles_dir(home)
    profiles: List[BusinessDNA] = []
    for path in sorted(directory.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            profiles.append(BusinessDNA.model_validate(raw))
        except (json.JSONDecodeError, OSError, ValueError):
            continue
    return profiles


def export_profile_for_agent(profile_id: str, *, home: Optional[Path] = None) -> str:
    """Compact text block for system-prompt injection."""
    profile = load_profile(profile_id, home=home)
    idn = profile.identity
    svc = profile.services
    icp = profile.icp
    voice = profile.brand_voice
    goals = profile.goals
    approval = profile.approval
    tools = profile.connected_tools

    lines = [
        f"# Business DNA — {idn.business_name}",
        f"profile_id: {profile.profile_id}",
        "",
        "## Identity",
        f"- Name: {idn.business_name}",
        f"- Website: {idn.website}",
        f"- Industry: {idn.industry} ({idn.business_type})",
        f"- Market: {idn.primary_market}",
        f"- Locations: {', '.join(idn.locations_served) or 'n/a'}",
        "",
        "## Services & offer",
        f"- Core services: {', '.join(svc.core_services)}",
        f"- Flagship: {svc.flagship_offer}",
        f"- Price range: {svc.price_range}",
        f"- USP: {svc.unique_selling_point}",
        "",
        "## Ideal client (ICP)",
        f"- Industries: {', '.join(icp.target_industries)}",
        f"- Size: {icp.target_business_size}",
        f"- Roles: {', '.join(icp.target_roles)}",
        f"- Pain points: {'; '.join(icp.pain_points)}",
        f"- Triggers: {'; '.join(icp.trigger_events)}",
        f"- Geo: {', '.join(icp.geographic_focus)}",
        "",
        "## Brand voice",
        f"- Tone: {voice.tone}",
        f"- Personality: {', '.join(voice.personality_words)}",
        f"- Avoid: {', '.join(voice.avoid_words)}",
        f"- Tagline: {voice.sample_tagline or 'n/a'}",
        "",
        "## Goals & KPIs",
        f"- Primary goal: {goals.primary_goal}",
        f"- Monthly leads: {goals.monthly_lead_target or 'n/a'}",
        f"- Target CPL (AUD): {goals.target_cpl or 'n/a'}",
        f"- Target ROAS: {goals.target_roas or 'n/a'}",
        f"- Key conversion: {goals.key_conversion_event}",
        "",
        "## Approval rules",
        f"- Auto-approve reports: {approval.auto_approve_reports}",
        f"- Approve emails: {approval.require_approval_for_emails}",
        f"- Approve ad changes: {approval.require_approval_for_ad_changes}",
        f"- Approve content publish: {approval.require_approval_for_content_publish}",
        f"- Contacts: {', '.join(approval.approval_contacts) or 'n/a'}",
        "",
        "## Connected tools",
        f"- GA4: {tools.ga4_property_id or 'n/a'}",
        f"- Google Ads: {tools.google_ads_customer_id or 'n/a'}",
        f"- Search Console: {tools.search_console_property or 'n/a'}",
        f"- Email: {tools.email_platform or 'n/a'}",
        f"- CRM: {tools.crm or 'n/a'}",
    ]
    if profile.luminara_notes:
        lines.extend(["", "## Luminara notes", *[f"- {n}" for n in profile.luminara_notes]])
    return "\n".join(lines)


def generate_icp_summary(profile_id: str, *, home: Optional[Path] = None) -> str:
    """Three-paragraph ICP summary for lead-gen and outreach."""
    profile = load_profile(profile_id, home=home)
    icp = profile.icp
    idn = profile.identity
    svc = profile.services

    industries = ", ".join(icp.target_industries) or "growth-stage SMEs"
    roles = ", ".join(icp.target_roles) or "decision-makers"
    pains = "; ".join(icp.pain_points) or "inconsistent pipeline and generic marketing"
    triggers = "; ".join(icp.trigger_events) or "seasonal demand shifts and competitive pressure"
    geo = ", ".join(icp.geographic_focus or idn.locations_served) or idn.primary_market

    p1 = (
        f"{idn.business_name} ({idn.industry}) sells {svc.flagship_offer or 'digital growth services'} "
        f"to {industries} organisations, typically {icp.target_business_size or 'small teams'} "
        f"in {geo}. Buyers are usually {roles}. "
        f"The offer is positioned around {svc.unique_selling_point or 'measurable outcomes'} "
        f"at {svc.price_range or 'a mid-market retainer'}."
    )
    p2 = (
        f"Their ideal prospects struggle with {pains}. "
        f"They respond when {triggers}. "
        f"Outreach should reference the prospect's real context — never mass-blast templates."
    )
    p3 = (
        f"Qualify for fit with {idn.business_name}'s {', '.join(svc.core_services) or 'service mix'} "
        f"and steer conversations toward {profile.goals.key_conversion_event}. "
        f"Primary commercial goal: {profile.goals.primary_goal}."
    )
    return f"{p1}\n\n{p2}\n\n{p3}"


def _normalize_updates(updates: dict, current: dict) -> dict:
    if any(k in updates for k in ("identity", "services", "icp", "brand_voice", "goals")):
        return updates
    flat = BusinessDNA.model_validate(current).to_flat_dict()
    flat.update(updates)
    merged = BusinessDNA.from_flat_dict(flat).model_dump(mode="python")
    merged["profile_id"] = current.get("profile_id")
    merged["created_at"] = current.get("created_at")
    return merged


def _deep_merge(base: dict, patch: dict) -> dict:
    out: dict[str, Any] = dict(base)
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out
