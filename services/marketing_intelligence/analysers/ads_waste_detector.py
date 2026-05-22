"""Google Ads waste and quality analysis."""

from __future__ import annotations

from typing import Any, Dict, List

from services.marketing_intelligence.models import AdsFindings, UnifiedFinding

WASTE_SPEND_THRESHOLD_AUD = 50.0
WASTE_DAYS = 30


class AdsWasteDetector:
    def analyse(self, ads: Dict[str, Any]) -> tuple[AdsFindings, List[UnifiedFinding]]:
        findings: List[UnifiedFinding] = []
        wasted_keywords: List[Dict[str, Any]] = []
        recommended_pauses: List[str] = []
        wasted_total = 0.0

        for kw in ads.get("keywords", []):
            spend = float(kw.get("spend", 0))
            conv = int(kw.get("conversions", 0))
            days = int(kw.get("days", WASTE_DAYS))
            if spend > WASTE_SPEND_THRESHOLD_AUD and conv == 0 and days >= WASTE_DAYS:
                wasted_keywords.append(kw)
                wasted_total += spend
                recommended_pauses.append(kw.get("keyword", "unknown"))

        low_qs = [
            ag for ag in ads.get("ad_groups", [])
            if float(ag.get("quality_score", 10)) < 6
        ]

        copy_issues: List[str] = []
        days_old = ads.get("ad_copy_last_updated_days")
        if days_old and int(days_old) > 60:
            copy_issues.append(f"Search ad copy not refreshed in {days_old} days — test new headlines.")

        summary = (
            f"Estimated ${wasted_total:.0f} AUD spent on {len(wasted_keywords)} keywords "
            f"with no conversions in {WASTE_DAYS} days."
            if wasted_keywords
            else "No high-spend zero-conversion keywords flagged this week."
        )

        if wasted_keywords:
            top = sorted(wasted_keywords, key=lambda k: k.get("spend", 0), reverse=True)[:3]
            names = ", ".join(f'"{k["keyword"]}"' for k in top)
            findings.append(
                UnifiedFinding(
                    source="google_ads",
                    category="waste",
                    title=f"Pause {len(wasted_keywords)} keywords wasting ~${wasted_total:.0f}/month",
                    summary=summary,
                    detail=(
                        f"Keywords with >${WASTE_SPEND_THRESHOLD_AUD:.0f} spend and zero conversions "
                        f"in {WASTE_DAYS} days: {names}. Pausing stops budget bleed without "
                        "affecting converters."
                    ),
                    impact_score=min(95.0, 40.0 + wasted_total / 10),
                    metrics={"wasted_spend_aud": wasted_total, "keywords": top},
                )
            )

        if low_qs:
            findings.append(
                UnifiedFinding(
                    source="google_ads",
                    category="quality",
                    title="Low Quality Score ad groups hurting CPC",
                    summary=f"{len(low_qs)} ad group(s) below QS 6.",
                    detail="Improve ad relevance and landing page match to lower cost per click.",
                    impact_score=55.0,
                    metrics={"ad_groups": low_qs},
                )
            )

        ads_findings = AdsFindings(
            wasted_spend_aud=wasted_total,
            top_wasted_keywords=wasted_keywords,
            low_qs_adgroups=low_qs,
            copy_freshness_issues=copy_issues,
            recommended_pauses=recommended_pauses,
            summary=summary,
        )
        return ads_findings, findings
