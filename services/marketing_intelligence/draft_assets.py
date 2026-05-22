"""Draft marketing assets for top-priority actions."""

from __future__ import annotations

from typing import List

from business_dna_schema.schema import BusinessDNA

from services.marketing_intelligence.models import ActionItem, DraftAsset


class DraftAssetGenerator:
    def draft_for_actions(
        self,
        actions: List[ActionItem],
        business_dna: BusinessDNA,
        *,
        limit: int = 3,
    ) -> tuple[List[DraftAsset], List[str]]:
        """Return drafts and list of action IDs that received a draft."""
        drafts: List[DraftAsset] = []
        drafted_ids: List[str] = []
        name = business_dna.identity.business_name
        location = (
            business_dna.identity.locations_served[0]
            if business_dna.identity.locations_served
            else business_dna.identity.primary_market
        )
        tone = business_dna.brand_voice.tone.lower()

        for action in actions[:limit]:
            content = self._draft_content(action, name, location, tone)
            if not content:
                continue
            drafts.append(
                DraftAsset(
                    action_id=action.id,
                    asset_type=self._asset_type(action.type),
                    title=action.title,
                    content=content,
                )
            )
            drafted_ids.append(action.id)

        return drafts, drafted_ids

    def _asset_type(self, action_type: str) -> str:
        return {
            "ADS": "ad_copy",
            "SEO": "meta_tags",
            "LEAD_GEN": "email_subject",
            "CONTENT": "blog_outline",
            "WEBSITE": "meta_tags",
        }.get(action_type, "recommendation")

    def _draft_content(
        self, action: ActionItem, name: str, location: str, tone: str
    ) -> str:
        if action.type == "ADS":
            return (
                f"**Headline A:** {name} — {location} leads without wasted spend\n"
                f"**Headline B:** Stop paying for clicks that never convert\n"
                f"**Description:** We audit your Google Ads and pause keywords that burn budget. "
                f"Tone: {tone}.\n"
                f"**CTA:** Book a free ads review"
            )
        if action.type == "SEO":
            return (
                f"**Suggested title (≤60 chars):** {name} | Digital Marketing {location}\n"
                f"**Meta description:** Trusted {location} team for SEO, ads, and content. "
                f"See what's working this week — book a call.\n"
                f"**Note:** Align with query intent from your Search Console quick-win list."
            )
        if action.type == "LEAD_GEN":
            return (
                f"**Subject A:** Your weekly marketing scorecard is ready\n"
                f"**Subject B:** 3 fixes that could save you money this month\n"
                f"**Preview:** Plain-English summary — no jargon, just what to do next."
            )
        if action.type == "WEBSITE":
            return (
                f"**Homepage title:** {name} — Marketing & Growth in {location}\n"
                f"**Meta description:** {business_dna_snippet(name, location)}\n"
                f"**Schema:** Add LocalBusiness JSON-LD with address and service area."
            )
        return f"**Action:** {action.title}\n\n{action.description}"

    def draft_content_for_action(self, action: ActionItem, dna: BusinessDNA) -> str:
        loc = dna.identity.locations_served[0] if dna.identity.locations_served else dna.identity.primary_market
        return self._draft_content(action, dna.identity.business_name, loc, dna.brand_voice.tone.lower())


def business_dna_snippet(name: str, location: str) -> str:
    return f"{name} helps businesses in {location} grow with clear, measurable marketing."
