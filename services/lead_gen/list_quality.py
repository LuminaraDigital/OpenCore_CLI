"""List quality scorecard before bulk outreach (cold outbound skills pattern)."""

from __future__ import annotations

from typing import Any, Dict, List


def score_lead_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Grade one lead dict (API shape or segment output)."""
    checks: List[Dict[str, Any]] = []
    points = 0
    max_pts = 80

    fit = float(row.get("fit_score") or 0)
    if fit >= 7:
        points += 15
        checks.append({"dim": "fit", "ok": True, "note": f"Strong fit ({fit})"})
    elif fit >= 5:
        points += 8
        checks.append({"dim": "fit", "ok": True, "note": f"Moderate fit ({fit})"})
    else:
        checks.append({"dim": "fit", "ok": False, "note": f"Low fit ({fit})"})

    if row.get("industry"):
        points += 10
        checks.append({"dim": "industry", "ok": True, "note": str(row["industry"])})
    else:
        checks.append({"dim": "industry", "ok": False, "note": "Missing industry"})

    if row.get("website"):
        points += 10
        checks.append({"dim": "website", "ok": True, "note": "Has website"})
    else:
        checks.append({"dim": "website", "ok": False, "note": "No website"})

    if row.get("location"):
        points += 5
        checks.append({"dim": "location", "ok": True, "note": str(row["location"])})
    else:
        checks.append({"dim": "location", "ok": False, "note": "No location"})

    if row.get("campaign_id"):
        points += 10
        checks.append({"dim": "campaign", "ok": True, "note": row["campaign_id"]})
    else:
        checks.append({"dim": "campaign", "ok": False, "note": "Unassigned campaign"})

    if row.get("sequence_template_id"):
        points += 10
        checks.append({"dim": "sequence", "ok": True, "note": row["sequence_template_id"]})
    else:
        checks.append({"dim": "sequence", "ok": False, "note": "No sequence template"})

    if row.get("suppressed"):
        checks.append({"dim": "suppression", "ok": False, "note": "Suppressed"})
    else:
        points += 10
        checks.append({"dim": "suppression", "ok": True, "note": "Sendable"})

    if row.get("email_draft"):
        points += 10
        checks.append({"dim": "draft", "ok": True, "note": "Draft ready"})
    else:
        checks.append({"dim": "draft", "ok": False, "note": "No email draft yet"})

    pct = int(100 * points / max_pts) if max_pts else 0
    grade = "A" if pct >= 80 else "B" if pct >= 65 else "C" if pct >= 50 else "D"
    return {
        "lead_id": row.get("id"),
        "business_name": row.get("business_name"),
        "score_pct": pct,
        "grade": grade,
        "checks": checks,
        "bulk_ready": pct >= 65 and not row.get("suppressed"),
    }


def score_lead_list(leads: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = [score_lead_row(l) for l in leads]
    bulk_ready = sum(1 for r in rows if r.get("bulk_ready"))
    avg = int(sum(r["score_pct"] for r in rows) / len(rows)) if rows else 0
    return {
        "count": len(rows),
        "bulk_ready_count": bulk_ready,
        "average_score_pct": avg,
        "leads": rows,
        "recommendation": (
            "Ready for bulk sequence apply."
            if bulk_ready >= max(1, len(rows) // 2)
            else "Improve fit/industry/drafts before bulk outreach."
        ),
    }
