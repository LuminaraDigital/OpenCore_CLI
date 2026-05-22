"""Build prioritised action queue from unified findings."""

from __future__ import annotations

import uuid
from typing import List

from business_dna_schema.schema import BusinessDNA

from services.marketing_intelligence.models import ActionItem, ActionType, UnifiedFinding

_EFFORT_BY_CATEGORY = {
    "waste": "quick_win",
    "quick_win": "quick_win",
    "seo": "quick_win",
    "traffic": "moderate",
    "ranking": "moderate",
    "quality": "moderate",
    "engagement": "quick_win",
    "underperform": "moderate",
    "landing_page": "moderate",
    "content": "project",
}

_TYPE_BY_SOURCE = {
    "ga4": "ANALYTICS",
    "google_ads": "ADS",
    "gsc": "SEO",
    "email": "LEAD_GEN",
    "website_scan": "WEBSITE",
}


class ActionQueueBuilder:
    def build_from_findings(
        self,
        findings_list: List[UnifiedFinding],
        business_dna: BusinessDNA,
    ) -> List[ActionItem]:
        actions: List[ActionItem] = []

        for f in findings_list:
            action_type = self._map_type(f)
            effort = _EFFORT_BY_CATEGORY.get(f.category, "moderate")
            impact_str = self._impact_text(f, business_dna)
            requires = self._requires_approval(action_type, business_dna)
            priority = self._priority_score(f.impact_score, effort, f.category)

            actions.append(
                ActionItem(
                    id=str(uuid.uuid4()),
                    type=action_type,
                    title=f.title,
                    description=f.detail or f.summary,
                    estimated_impact=impact_str,
                    effort=effort,  # type: ignore[arg-type]
                    draft_available=False,
                    requires_approval=requires,
                    priority_score=priority,
                )
            )

        actions.sort(key=lambda a: (-a.priority_score, a.effort != "quick_win"))
        return actions

    def attach_drafts(
        self, actions: List[ActionItem], drafted_action_ids: List[str]
    ) -> List[ActionItem]:
        drafted = set(drafted_action_ids)
        out: List[ActionItem] = []
        for a in actions:
            out.append(
                ActionItem(
                    id=a.id,
                    type=a.type,
                    title=a.title,
                    description=a.description,
                    estimated_impact=a.estimated_impact,
                    effort=a.effort,
                    draft_available=a.id in drafted,
                    requires_approval=a.requires_approval,
                    priority_score=a.priority_score,
                    draft_content=a.draft_content,
                )
            )
        return out

    def _map_type(self, finding: UnifiedFinding) -> ActionType:
        if finding.category in ("waste", "quality"):
            return "ADS"
        if finding.category in ("quick_win", "ranking", "seo"):
            return "SEO"
        if finding.source == "email":
            return "LEAD_GEN"
        if finding.source == "website_scan":
            return "WEBSITE"
        return _TYPE_BY_SOURCE.get(finding.source, "ANALYTICS")  # type: ignore[return-value]

    def _impact_text(self, finding: UnifiedFinding, dna: BusinessDNA) -> str:
        metrics = finding.metrics or {}
        if "wasted_spend_aud" in metrics:
            spend = metrics["wasted_spend_aud"]
            return f"Save ~${spend:.0f}/month in wasted ad spend"
        if finding.category == "quick_win":
            return "More clicks from existing rankings without extra ad spend"
        if dna.goals.primary_goal == "Lead Generation":
            return "Improve lead flow from search and site visits"
        return "Measurable improvement to marketing efficiency"

    def _requires_approval(self, action_type: ActionType, dna: BusinessDNA) -> bool:
        rules = dna.approval
        if action_type == "ADS" and rules.require_approval_for_ad_changes:
            return True
        if action_type in ("CONTENT", "LEAD_GEN") and rules.require_approval_for_emails:
            return True
        return not rules.auto_approve_reports

    def _priority_score(self, impact: float, effort: str, category: str) -> float:
        effort_bonus = {"quick_win": 15, "moderate": 5, "project": 0}.get(effort, 5)
        urgency = 10 if category in ("waste", "quick_win") else 0
        return min(100.0, impact * 0.85 + effort_bonus + urgency)
