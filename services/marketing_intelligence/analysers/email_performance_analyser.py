"""Email marketing performance analysis."""

from __future__ import annotations

from typing import Any, Dict, List

from services.marketing_intelligence.models import EmailFindings, UnifiedFinding

ANOMALY_THRESHOLD = 15.0


class EmailPerformanceAnalyser:
    def analyse(self, email: Dict[str, Any]) -> tuple[EmailFindings, List[UnifiedFinding]]:
        findings: List[UnifiedFinding] = []
        if not email:
            empty = EmailFindings(summary="Email platform not connected.")
            return empty, findings

        open_b = email.get("open_rate", {})
        click_b = email.get("click_rate", {})
        open_delta = open_b.get("wow_change")
        click_delta = click_b.get("wow_change")

        under = [
            c["name"]
            for c in email.get("campaigns", [])
            if float(c.get("open_rate", 0)) < 0.25
        ]

        summary_parts = []
        if open_delta is not None:
            summary_parts.append(f"Open rate {open_delta:+.0f}% week-on-week.")
        if click_delta is not None:
            summary_parts.append(f"Click rate {click_delta:+.0f}%.")
        summary = " ".join(summary_parts) or "Email performance steady."

        if open_delta and open_delta >= ANOMALY_THRESHOLD:
            findings.append(
                UnifiedFinding(
                    source="email",
                    category="engagement",
                    title="Email open rate improved strongly",
                    summary=summary,
                    detail="Subject lines and send timing may be working — replicate on the next send.",
                    impact_score=45.0,
                    metrics={"open_rate_wow": open_delta},
                )
            )

        if under:
            findings.append(
                UnifiedFinding(
                    source="email",
                    category="underperform",
                    title="Re-engagement campaign underperforming",
                    summary=f"{len(under)} campaign(s) below 25% open rate.",
                    detail="Tighten audience segment or refresh offer before the next blast.",
                    impact_score=40.0,
                    metrics={"campaigns": under},
                )
            )

        email_findings = EmailFindings(
            open_rate_delta=open_delta,
            click_rate_delta=click_delta,
            top_subject_lines=email.get("top_subject_lines", []),
            underperforming_campaigns=under,
            summary=summary,
        )
        return email_findings, findings
