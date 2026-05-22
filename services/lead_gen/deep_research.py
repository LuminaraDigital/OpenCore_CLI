"""Deep personalisation signals — web search for LinkedIn, GMB/reviews, news."""

from __future__ import annotations

import logging
import os
from typing import List, Optional

import httpx

from services.lead_gen.models import LeadCandidate, PersonalisationResearch

logger = logging.getLogger(__name__)
_TAVILY_URL = "https://api.tavily.com/search"
_TIMEOUT = 18.0


def _tavily_search(query: str, *, max_results: int = 5) -> List[dict]:
    key = (os.environ.get("TAVILY_API_KEY") or "").strip()
    if not key:
        return []
    try:
        r = httpx.post(
            _TAVILY_URL,
            json={
                "api_key": key,
                "query": query,
                "max_results": max_results,
                "search_depth": "basic",
                "include_answer": False,
            },
            timeout=_TIMEOUT,
        )
        r.raise_for_status()
        return list(r.json().get("results") or [])
    except Exception as exc:
        logger.debug("Tavily search skipped (%s): %s", query[:60], exc)
        return []


def _snippet_from_result(row: dict, max_len: int = 220) -> str:
    title = (row.get("title") or "").strip()
    content = (row.get("content") or row.get("snippet") or "").strip()
    text = f"{title}: {content}" if title else content
    return text[:max_len].strip()


def enrich_deep_signals(
    research: PersonalisationResearch,
    lead: LeadCandidate,
) -> PersonalisationResearch:
    """Layer LinkedIn / Maps reviews / news on top of website crawl."""
    name = lead.business_name.strip()
    loc = (lead.location or "").strip()
    if not name:
        return research

    queries = [
        (f'"{name}" {loc} Google reviews', "gmb_reviews"),
        (f'"{name}" {loc} site:linkedin.com', "linkedin"),
        (f'"{name}" {loc} news OR announced OR expansion', "news"),
    ]
    for q, kind in queries:
        rows = _tavily_search(q, max_results=4)
        if not rows:
            continue
        research.enrichment_sources.append(kind)
        for row in rows:
            snip = _snippet_from_result(row)
            if not snip:
                continue
            url = (row.get("url") or "").lower()
            if kind == "linkedin" and "linkedin.com" in url:
                if snip not in research.linkedin_snippets:
                    research.linkedin_snippets.append(snip)
            elif kind == "news":
                if snip not in research.news_mentions:
                    research.news_mentions.append(snip)
            elif kind == "gmb_reviews":
                if snip not in research.gmb_review_quotes:
                    research.gmb_review_quotes.append(snip)

    if research.gmb_review_quotes and not research.striking_gap:
        research.striking_gap = research.gmb_review_quotes[0]
    elif research.news_mentions and not research.striking_gap:
        research.striking_gap = f"Recent mention: {research.news_mentions[0]}"
    elif research.linkedin_snippets and not research.striking_gap:
        research.striking_gap = research.linkedin_snippets[0]

    return research
