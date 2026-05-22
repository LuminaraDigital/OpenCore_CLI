"""GA4 traffic analysis."""

from __future__ import annotations

from typing import Any, Dict, List

from services.marketing_intelligence.models import Anomaly, TrafficFindings, UnifiedFinding

ANOMALY_THRESHOLD = 15.0


class TrafficAnalyser:
    def analyse(self, ga4: Dict[str, Any]) -> tuple[TrafficFindings, List[UnifiedFinding]]:
        findings: List[UnifiedFinding] = []
        anomalies: List[Anomaly] = []

        sessions = ga4.get("sessions", {})
        users = ga4.get("users", {})
        conversions = ga4.get("conversions", {})
        cr = ga4.get("conversion_rate", {})

        for label, block, source_key in (
            ("Sessions", sessions, "sessions"),
            ("Users", users, "users"),
            ("Conversions", conversions, "conversions"),
        ):
            wow = block.get("wow_change")
            if wow is not None and abs(wow) >= ANOMALY_THRESHOLD:
                direction = "up" if wow > 0 else "down"
                cause = self._explain_change(source_key, wow, ga4)
                anomalies.append(
                    Anomaly(
                        metric=label,
                        change_percent=wow,
                        direction=direction,
                        likely_cause=cause,
                        source="ga4",
                    )
                )

        organic_drop = None
        for row in ga4.get("source_medium", []):
            sm = row.get("source_medium", "")
            wow = row.get("wow_change", 0)
            if "organic" in sm.lower() and wow <= -ANOMALY_THRESHOLD:
                organic_drop = row
                algo = ga4.get("algorithm_note", "a recent search update")
                detail = (
                    f"Organic traffic dropped {abs(wow):.0f}% week-on-week. "
                    f"Likely drivers: {algo}, and weaker rankings on key service pages."
                )
                findings.append(
                    UnifiedFinding(
                        source="ga4",
                        category="traffic",
                        title="Organic traffic declined sharply",
                        summary=detail,
                        detail=detail,
                        impact_score=72.0,
                        metrics={"wow_change": wow, "source_medium": sm},
                    )
                )

        cr_delta = cr.get("wow_change")
        landing = ga4.get("top_landing_pages", [])
        services_page = next((p for p in landing if "/services" in p.get("path", "")), None)

        summary_parts = []
        if sessions.get("wow_change") is not None:
            summary_parts.append(
                f"Sessions {sessions['wow_change']:+.0f}% vs last week "
                f"({sessions.get('current', '?')} total)."
            )
        if conversions.get("wow_change") is not None:
            summary_parts.append(
                f"Conversions {conversions['wow_change']:+.0f}% despite traffic changes."
            )
        if organic_drop:
            summary_parts.append("Organic search is the main drag on volume.")

        summary = " ".join(summary_parts) or "Traffic held steady week-on-week."

        if services_page and services_page.get("previous_position_note"):
            note = services_page["previous_position_note"]
            findings.append(
                UnifiedFinding(
                    source="ga4",
                    category="landing_page",
                    title="/services page losing visibility",
                    summary=note,
                    detail=(
                        f"Your /services page still drives traffic but {note}. "
                        "Refresh on-page copy and internal links to that URL."
                    ),
                    impact_score=65.0,
                    metrics=services_page,
                )
            )

        traffic = TrafficFindings(
            summary=summary,
            anomalies=anomalies,
            top_landing_pages=landing,
            source_changes=ga4.get("source_medium", []),
            conversion_rate_delta=cr_delta,
        )
        return traffic, findings

    def _explain_change(self, metric: str, wow: float, ga4: Dict[str, Any]) -> str:
        if metric == "sessions" and wow < 0:
            algo = ga4.get("algorithm_note")
            if algo:
                return f"Volume down; {algo} may have affected rankings."
            return "Fewer people reached the site — check paid pauses and organic rankings."
        if metric == "conversions" and wow > 0:
            return "More goal completions — often a better landing page or offer clarity."
        if wow > 0:
            return f"{metric.title()} improved week-on-week."
        return f"{metric.title()} declined week-on-week — review channel mix."
