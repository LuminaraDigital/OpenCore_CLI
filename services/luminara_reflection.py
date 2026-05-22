"""Post-campaign reflection — lessons learned written to persistent memory."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from services.luminara_memory.store import append_campaign_result, append_lesson


def reflect_campaign_run(
    profile_id: str,
    stats: Dict[str, Any],
    *,
    trigger: str = "campaign_run",
) -> Dict[str, Any]:
    """
    Summarize campaign performance and persist a lesson + result row.
    Uses heuristics only (no extra LLM call) for reliability.
    """
    by_campaign = stats.get("by_campaign") or {}
    lead_count = int(stats.get("lead_count") or stats.get("leads") or 0)
    warm = int(stats.get("total_warm") or stats.get("warm") or 0)
    suppressed = int(stats.get("total_suppressed") or stats.get("suppressed") or 0)

    lessons: List[str] = []
    if lead_count == 0:
        lessons.append("No leads in pipeline yet — research ICP prospects before scaling sequences.")
    else:
        lessons.append(
            f"Pipeline has {lead_count} leads; warm branch {warm}, suppressed {suppressed}."
        )

    best_cid = None
    best_leads = 0
    for cid, bucket in by_campaign.items():
        n = int((bucket or {}).get("leads", 0))
        if n > best_leads:
            best_leads = n
            best_cid = cid
    if best_cid and best_leads > 0:
        lessons.append(
            f"Strongest campaign bucket: `{best_cid}` with {best_leads} leads — double down or clone template."
        )
    if warm > 0 and lead_count > 0 and warm / max(lead_count, 1) > 0.2:
        lessons.append("Warm engagement rate is healthy — prioritize follow-ups in send window.")

    templates = stats.get("templates") or {}
    if templates:
        top = max(templates.items(), key=lambda x: x[1])
        lessons.append(f"Most-used sequence template: `{top[0]}` on {top[1]} leads.")

    summary = " ".join(lessons)[:1800]
    lesson_row = append_lesson(
        profile_id,
        summary=summary,
        category="campaign",
        source=trigger,
        metadata={"lead_count": lead_count, "by_campaign_keys": list(by_campaign.keys())[:20]},
    )

    result_rows = []
    for cid, bucket in list(by_campaign.items())[:10]:
        result_rows.append(
            append_campaign_result(
                profile_id,
                campaign_id=str(cid),
                stats=bucket if isinstance(bucket, dict) else {"raw": bucket},
                note=summary[:200],
            )
        )

    if not result_rows and lead_count >= 0:
        append_campaign_result(
            profile_id,
            campaign_id="_pipeline",
            stats={
                "lead_count": lead_count,
                "total_warm": warm,
                "total_suppressed": suppressed,
            },
            note=summary[:200],
        )

    return {"lesson": lesson_row, "summary": summary}
