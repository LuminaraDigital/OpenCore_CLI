"""Lightweight website scan when connectors are missing."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse

import requests

from services.marketing_intelligence.models import UnifiedFinding, WebsiteFindings

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None  # type: ignore

DEFAULT_PATHS = ["/", "/services", "/about", "/contact", "/blog"]
TIMEOUT = 12
USER_AGENT = "LuminaraIntelBot/1.0 (+https://luminara.digital)"


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: List[str] = []
        self.title: Optional[str] = None
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title and self.title is None:
            self.title = data.strip()


class WebsiteOpportunityScanner:
    def scan(self, base_url: str, max_pages: int = 10) -> tuple[WebsiteFindings, List[UnifiedFinding]]:
        findings: List[UnifiedFinding] = []
        missing_titles: List[Dict[str, str]] = []
        missing_schema: List[str] = []
        mobile_issues: List[str] = []
        content_gaps: List[str] = []
        visited: Set[str] = set()
        to_visit = [self._normalise_url(base_url)]

        if not to_visit[0]:
            empty = WebsiteFindings(
                summary="No website URL in Business DNA — add your site to unlock scans.",
            )
            return empty, findings

        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        while to_visit and len(visited) < max_pages:
            url = to_visit.pop(0)
            if url in visited:
                continue
            visited.add(url)
            try:
                resp = session.get(url, timeout=TIMEOUT, allow_redirects=True)
            except requests.RequestException:
                continue
            if resp.status_code >= 400:
                continue

            html = resp.text
            title, has_schema, viewport_ok = self._parse_page(html)

            if not title or len(title) < 10:
                missing_titles.append({"url": url, "issue": "missing or very short title"})

            if not has_schema:
                missing_schema.append(url)

            if not viewport_ok:
                mobile_issues.append(f"No mobile viewport meta on {url}")

            if BeautifulSoup:
                soup = BeautifulSoup(html, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    full = urljoin(url, href)
                    if self._same_site(base_url, full) and full not in visited and full not in to_visit:
                        if len(to_visit) + len(visited) < max_pages:
                            to_visit.append(full)
            else:
                parser = _LinkParser()
                try:
                    parser.feed(html)
                except Exception:
                    pass
                for href in parser.links:
                    full = urljoin(url, href)
                    if self._same_site(base_url, full) and full not in visited:
                        to_visit.append(full)

        if not visited:
            summary = f"Could not reach {base_url} — check URL and SSL."
            return WebsiteFindings(summary=summary), findings

        elapsed_hint = "moderate" if len(visited) >= 3 else "unknown"
        if missing_titles:
            content_gaps.append("Several pages need unique, keyword-aware title tags.")
        if missing_schema:
            content_gaps.append("Add LocalBusiness or FAQ schema on key service pages.")

        if missing_titles:
            findings.append(
                UnifiedFinding(
                    source="website_scan",
                    category="seo",
                    title=f"Fix meta titles on {len(missing_titles)} page(s)",
                    summary="Missing or weak title tags limit clicks from search results.",
                    detail="Each important page needs a unique title under ~60 characters with the main service + location.",
                    impact_score=58.0,
                    metrics={"pages": missing_titles[:5]},
                )
            )

        website = WebsiteFindings(
            missing_meta_titles=missing_titles,
            missing_schema=missing_schema,
            page_speed_estimate=f"Not measured live; {len(visited)} pages crawled ({elapsed_hint} load).",
            mobile_issues_detected=mobile_issues,
            content_gaps=content_gaps,
            summary=(
                f"Scanned {len(visited)} pages on {base_url}. "
                f"{len(missing_titles)} title issues, {len(missing_schema)} without structured data."
            ),
        )
        return website, findings

    def _parse_page(self, html: str) -> tuple[Optional[str], bool, bool]:
        if BeautifulSoup:
            soup = BeautifulSoup(html, "html.parser")
            title_tag = soup.find("title")
            title = title_tag.get_text(strip=True) if title_tag else None
            has_schema = bool(
                soup.find("script", attrs={"type": re.compile(r"ld\+json", re.I)})
            )
            viewport = soup.find("meta", attrs={"name": re.compile(r"viewport", re.I)})
            return title, has_schema, viewport is not None

        parser = _LinkParser()
        try:
            parser.feed(html)
        except Exception:
            pass
        has_schema = "application/ld+json" in html.lower()
        viewport_ok = 'name="viewport"' in html.lower() or "name='viewport'" in html.lower()
        return parser.title, has_schema, viewport_ok

    def _normalise_url(self, url: str) -> str:
        url = (url or "").strip()
        if not url:
            return ""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        return url.rstrip("/")

    def _same_site(self, base: str, candidate: str) -> bool:
        try:
            return urlparse(base).netloc == urlparse(candidate).netloc
        except Exception:
            return False
