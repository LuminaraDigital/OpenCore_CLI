"""Website and GMB signal gathering for personalisation."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import httpx

from services.lead_gen.models import PersonalisationResearch

USER_AGENT = "LuminaraLeadGen/1.0"
TIMEOUT = 12.0

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None  # type: ignore


class _SimpleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title: Optional[str] = None
        self.h1s: List[str] = []
        self._in_title = False
        self._in_h1 = False

    def handle_starttag(self, tag: str, attrs: List) -> None:
        if tag == "title":
            self._in_title = True
        if tag == "h1":
            self._in_h1 = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "h1":
            self._in_h1 = False

    def handle_data(self, data: str) -> None:
        if self._in_title and self.title is None:
            self.title = data.strip()
        if self._in_h1:
            text = data.strip()
            if text:
                self.h1s.append(text)


def normalise_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def crawl_website_signals(url: str) -> PersonalisationResearch:
    research = PersonalisationResearch()
    url = normalise_url(url)
    if not url:
        research.crawl_errors.append("No website URL")
        return research

    try:
        r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, follow_redirects=True)
        r.raise_for_status()
        html = r.text
    except httpx.HTTPError as exc:
        research.crawl_errors.append(str(exc))
        return research

    if BeautifulSoup:
        soup = BeautifulSoup(html, "html.parser")
        if soup.title:
            research.page_titles.append(soup.title.get_text(strip=True))
        for meta in soup.find_all("meta", attrs={"name": re.compile(r"description", re.I)}):
            content = meta.get("content")
            if content:
                research.meta_descriptions.append(content.strip())
        for h1 in soup.find_all("h1"):
            text = h1.get_text(strip=True)
            if text:
                research.h1s.append(text)
        for btn in soup.find_all(["a", "button"]):
            text = btn.get_text(strip=True)
            if text and len(text) < 60 and any(
                w in text.lower() for w in ("book", "call", "quote", "contact", "enquire")
            ):
                research.cta_texts.append(text)
    else:
        parser = _SimpleParser()
        parser.feed(html)
        if parser.title:
            research.page_titles.append(parser.title)
        research.h1s.extend(parser.h1s)

    research.striking_gap = _infer_gap(research)
    return research


def enrich_gmb_signals(
    research: PersonalisationResearch,
    *,
    review_count: Optional[int] = None,
    rating: Optional[float] = None,
    last_post_days: Optional[int] = None,
) -> PersonalisationResearch:
    """Apply GMB fields from fixtures or future SerpAPI integration."""
    research.gmb_review_count = review_count
    research.gmb_rating = rating
    research.gmb_last_post_days_ago = last_post_days
    if review_count and rating and not research.striking_gap:
        research.striking_gap = (
            f"Google rating at {rating} with {review_count} reviews — "
            "strong social proof but site may not convert that trust."
        )
    return research


def detect_ads_signal(website: str, *, running_ads: Optional[bool] = None) -> Optional[bool]:
    """Placeholder for SerpAPI; fixtures pass explicit bool."""
    return running_ads


def _infer_gap(research: PersonalisationResearch) -> str:
    if not research.page_titles or any(len(t) < 12 for t in research.page_titles):
        return "Homepage title tag is missing or too short — hurts click-through from search."
    if not research.meta_descriptions:
        return "No meta description on the homepage — Google writes your snippet for you."
    if research.h1s and "welcome" in research.h1s[0].lower():
        return "Generic H1 ('Welcome') — doesn't state what you do or who you help."
    if not research.cta_texts:
        return "No obvious booking/contact CTA above the fold on the homepage."
    return (
        research.meta_descriptions[0][:120] + "..."
        if research.meta_descriptions
        else "Site loads but offer clarity could be sharper."
    )
