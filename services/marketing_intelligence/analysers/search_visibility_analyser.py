"""Google Search Console visibility analysis."""

from __future__ import annotations

from typing import Any, Dict, List

from services.marketing_intelligence.models import SearchFindings, UnifiedFinding

ANOMALY_THRESHOLD = 15.0


class SearchVisibilityAnalyser:
    def analyse(self, gsc: Dict[str, Any]) -> tuple[SearchFindings, List[UnifiedFinding]]:
        findings: List[UnifiedFinding] = []
        queries = gsc.get("queries", [])

        quick_wins: List[Dict[str, Any]] = []
        ctr_under: List[Dict[str, Any]] = []
        position_drops: List[Dict[str, Any]] = []
        snippet_ops: List[Dict[str, Any]] = []

        for q in queries:
            pos = float(q.get("position", 99))
            imp = int(q.get("impressions", 0))
            ctr = float(q.get("ctr", 0))
            prev_pos = q.get("previous_position")
            query_text = q.get("query", "")

            if 4 <= pos <= 10 and imp >= 1000 and ctr < 0.035:
                quick_wins.append(q)

            if imp >= 1500 and ctr < 0.03:
                ctr_under.append(q)

            if prev_pos is not None and float(prev_pos) - pos >= 1.5:
                position_drops.append(q)

            if 1 <= pos <= 3 and imp >= 2000:
                snippet_ops.append(q)

        local_gaps: List[str] = []
        for q in queries:
            if "near me" in q.get("query", "").lower() and float(q.get("position", 99)) > 5:
                local_gaps.append(
                    f"Improve local signals for '{q['query']}' (position {q['position']:.1f})."
                )

        if quick_wins:
            qw = quick_wins[0]
            findings.append(
                UnifiedFinding(
                    source="gsc",
                    category="quick_win",
                    title="Quick-win SEO: improve titles for page-2 queries",
                    summary=(
                        f"'{qw['query']}' ranks ~{qw['position']:.1f} with "
                        f"{qw['impressions']:,} impressions but only {qw['ctr']*100:.1f}% CTR."
                    ),
                    detail=(
                        "Queries on page 1–2 with high impressions and low click-through "
                        "often need a clearer title tag and meta description — small edits, fast impact."
                    ),
                    impact_score=70.0,
                    metrics={"query": qw},
                )
            )

        for drop in position_drops[:2]:
            findings.append(
                UnifiedFinding(
                    source="gsc",
                    category="ranking",
                    title=f"Ranking slip: '{drop['query']}'",
                    summary=(
                        f"Dropped from ~{drop['previous_position']:.1f} to {drop['position']:.1f}."
                    ),
                    detail="Review content freshness, internal links, and competitor pages for this term.",
                    impact_score=60.0,
                    metrics=drop,
                )
            )

        imp_total = gsc.get("impressions_total", {})
        imp_wow = None
        if imp_total.get("current") and imp_total.get("previous"):
            imp_wow = (
                (imp_total["current"] - imp_total["previous"]) / imp_total["previous"] * 100
            )

        summary = (
            f"{len(quick_wins)} quick-win queries; {len(position_drops)} terms lost ground."
            if quick_wins or position_drops
            else "Search visibility stable — no major ranking shocks."
        )

        search = SearchFindings(
            top_opportunity_queries=quick_wins,
            ctr_underperformers=ctr_under,
            position_drops=position_drops,
            featured_snippet_opportunities=snippet_ops,
            local_seo_gaps=local_gaps,
            summary=summary,
        )
        return search, findings
