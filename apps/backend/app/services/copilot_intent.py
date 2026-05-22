"""Intent detection + automatic preflight tool execution for Luminara chat."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# --- Intent signals (keyword / pattern heuristics) ---

_RE_URL = re.compile(r"https?://[^\s\])>\"']+", re.I)
_KNOWN_LOCATIONS = (
    "Box Hill",
    "Melbourne",
    "Sydney",
    "Brisbane",
    "Perth",
    "Adelaide",
    "Canberra",
    "Geelong",
)
_RE_LOCATION = re.compile(
    r"\b(?:in|near|around)\s+([A-Za-z]+(?:\s+[A-Za-z]+){0,3}(?:\s+VIC|\s+NSW|\s+QLD|\s+Victoria)?)\b"
    r"|"
    r"\b("
    + "|".join(re.escape(x) for x in _KNOWN_LOCATIONS)
    + r")\b(?:\s+(?:VIC|Victoria|NSW|QLD))?"
    r"|"
    r"\bbusiness(?:es)?\s+in\s+([A-Za-z]+(?:\s+[A-Za-z])?)\b",
    re.I,
)
_RE_LEAD_RESEARCH = re.compile(
    r"\b(?:business(?:es)?|leads?|prospect|outreach|cold\s+email|"
    r"google\s+(?:business\s+)?profile|gmb|google\s+ads|"
    r"social\s+media|email|phone\s+number|contact)\b",
    re.I,
)
_RE_WEB_FACTS = re.compile(
    r"\b(?:search|find|look\s+up|research|discover|list|who\s+are|"
    r"what\s+are|current|latest|today|verify|check\s+if|poor|ranking|"
    r"competitor|market)\b",
    re.I,
)
_RE_BROWSER = re.compile(
    r"\b(?:open\s+(?:the\s+)?(?:site|page|url)|browse|click|fill\s+form|"
    r"scrape\s+this\s+page|login\s+to)\b",
    re.I,
)
_RE_EXTRACT = re.compile(
    r"\b(?:scrape|extract|crawl|read\s+(?:this\s+)?(?:page|url|website))\b",
    re.I,
)


@dataclass
class PreflightAction:
    tool: str
    args: Dict[str, Any]
    reason: str


@dataclass
class PreflightResult:
    tool: str
    args: Dict[str, Any]
    success: bool
    summary: str
    raw: str


def detect_intents(user_message: str) -> List[str]:
    """Return ordered intent tags for a user message."""
    text = (user_message or "").strip()
    if not text:
        return []

    intents: List[str] = []
    if _RE_LEAD_RESEARCH.search(text):
        intents.append("lead_research")
    if _RE_WEB_FACTS.search(text) or _RE_LEAD_RESEARCH.search(text):
        intents.append("web_search")
    if _RE_EXTRACT.search(text) or _RE_URL.search(text):
        intents.append("web_extract")
    if _RE_BROWSER.search(text):
        intents.append("browser")
    if not intents and len(text) > 20:
        intents.append("web_search")
    return intents


def _location_hint(text: str) -> str:
    for loc in _KNOWN_LOCATIONS:
        if re.search(rf"\b{re.escape(loc)}\b", text, re.I):
            return loc
    m = _RE_LOCATION.search(text)
    if not m:
        return ""
    for g in m.groups():
        if g and str(g).strip():
            hint = str(g).strip()
            if hint.lower() in {x.lower() for x in _KNOWN_LOCATIONS}:
                return hint
            if len(hint.split()) >= 2 or hint[0].isupper():
                return hint
    return ""


def _search_queries(user_message: str, intents: List[str]) -> List[str]:
    """Build 1–3 focused Tavily queries from the user request."""
    text = user_message.strip()
    loc = _location_hint(text)
    queries: List[str] = []

    if "lead_research" in intents:
        base = loc or "local area"
        if base.lower() == "box hill":
            base = "Box Hill Victoria Australia"
        queries.extend(
            [
                f"{base} small businesses directory contact email",
                f"{base} businesses Google Business Profile reviews weak",
                f"{base} local services companies social media",
            ]
        )
    elif loc:
        queries.append(f"{loc} {text[:120]}")
    else:
        queries.append(text[:200])

    seen: set[str] = set()
    out: List[str] = []
    for q in queries:
        qn = re.sub(r"\s+", " ", q).strip()
        if qn and qn.lower() not in seen:
            seen.add(qn.lower())
            out.append(qn)
    return out[:3]


def plan_preflight_actions(
    user_message: str, intents: Optional[List[str]] = None
) -> List[PreflightAction]:
    """Map user message → tools to run automatically before the LLM turn."""
    intents = intents or detect_intents(user_message)
    actions: List[PreflightAction] = []

    if "web_search" in intents or "lead_research" in intents:
        for query in _search_queries(user_message, intents):
            actions.append(
                PreflightAction(
                    tool="web_search",
                    args={"query": query, "limit": 8},
                    reason=f"Auto-search: {query[:60]}",
                )
            )

    for url in _RE_URL.findall(user_message)[:2]:
        actions.append(
            PreflightAction(
                tool="web_extract",
                args={"urls": [url.rstrip(".,;")]},
                reason=f"Auto-extract: {url[:50]}",
            )
        )

    if "web_extract" in intents and not any(a.tool == "web_extract" for a in actions):
        loc = _location_hint(user_message)
        if loc:
            actions.append(
                PreflightAction(
                    tool="web_search",
                    args={"query": f"{loc} business website contact page", "limit": 5},
                    reason="Find URLs to extract",
                )
            )

    return actions[:4]


def _summarize_web_search(raw_json: str) -> str:
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        return raw_json[:800]
    if not data.get("success"):
        return str(data.get("error") or "search failed")[:500]
    rows = (data.get("data") or {}).get("web") or []
    lines = []
    for i, row in enumerate(rows[:8], 1):
        title = row.get("title") or "—"
        url = row.get("url") or ""
        desc = (row.get("description") or "")[:160]
        lines.append(f"{i}. {title} — {url}\n   {desc}")
    return "\n".join(lines) if lines else "No results."


def _summarize_web_extract(raw_json: str) -> str:
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        return raw_json[:800]
    if not data.get("success"):
        return str(data.get("error") or "extract failed")[:500]
    content = data.get("data") or data.get("content") or ""
    if isinstance(content, dict):
        content = content.get("markdown") or content.get("text") or str(content)
    return str(content)[:2000]


def execute_preflight(
    actions: List[PreflightAction],
    *,
    tool_start_callback: Optional[Any] = None,
) -> Tuple[str, List[PreflightResult]]:
    """Run planned tools synchronously; return context block + structured results."""
    from hermes_cli.plugins import discover_plugins

    discover_plugins()
    import model_tools  # noqa: F401 — register tools + web providers

    from model_tools import handle_function_call

    results: List[PreflightResult] = []
    blocks: List[str] = []

    for i, action in enumerate(actions):
        if tool_start_callback:
            try:
                tool_start_callback(
                    f"preflight-{i}-{action.tool}",
                    action.tool,
                    action.args,
                )
            except Exception:
                pass
        try:
            raw = handle_function_call(
                action.tool,
                action.args,
                task_id="luminara-copilot-preflight",
            )
            if action.tool == "web_search":
                summary = _summarize_web_search(raw)
            elif action.tool == "web_extract":
                summary = _summarize_web_extract(raw)
            else:
                summary = raw[:1500]
            ok = '"success": true' in raw or '"success":true' in raw
            results.append(
                PreflightResult(
                    tool=action.tool,
                    args=action.args,
                    success=ok,
                    summary=summary,
                    raw=raw,
                )
            )
            blocks.append(
                f"### {action.tool} — {action.reason}\n"
                f"Query/args: `{json.dumps(action.args, ensure_ascii=False)}`\n"
                f"{summary}\n"
            )
            logger.info("Preflight %s ok=%s", action.tool, ok)
        except Exception as exc:
            logger.warning("Preflight %s failed: %s", action.tool, exc)
            results.append(
                PreflightResult(
                    tool=action.tool,
                    args=action.args,
                    success=False,
                    summary=str(exc),
                    raw="",
                )
            )
            blocks.append(f"### {action.tool} — failed\n{exc}\n")

    if not blocks:
        return "", results

    context = (
        "## Live tool results (auto-run before your reply)\n"
        "These were fetched automatically. Use them as ground truth. "
        "Call additional tools (`web_extract`, `browser_navigate`) only if you need "
        "more detail on a specific URL. Never say you lack web access.\n\n"
        + "\n".join(blocks)
    )
    return context, results


def _parse_web_search_summary(summary: str) -> List[Dict[str, str]]:
    """Parse numbered lines from _summarize_web_search into structured rows."""
    entries: List[Dict[str, str]] = []
    lines = (summary or "").splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^\d+\.\s+(.+?)\s+—\s+(\S+)", lines[i].strip())
        if m:
            title = m.group(1).strip()
            url = m.group(2).strip().rstrip(".,;)")
            note = ""
            if i + 1 < len(lines) and lines[i + 1].startswith("   "):
                note = lines[i + 1].strip()
                i += 1
            entries.append({"title": title, "url": url, "note": note})
        i += 1
    return entries


def _extract_preflight_search_sections(preflight_context: str) -> List[Dict[str, Any]]:
    """Split agent preflight context into per-query search sections."""
    text = (preflight_context or "").strip()
    if "## Live tool results" in text:
        text = text.split("## Live tool results", 1)[-1]
        if "\n\n" in text:
            text = text.split("\n\n", 1)[-1]
    sections: List[Dict[str, Any]] = []
    for chunk in re.split(r"\n### web_search\s+—\s+", text):
        chunk = chunk.strip()
        if not chunk:
            continue
        lines = chunk.split("\n", 1)
        label = lines[0].strip()
        body = lines[1] if len(lines) > 1 else ""
        query = ""
        qm = re.search(r'"query":\s*"([^"]+)"', body)
        if qm:
            query = qm.group(1)
        summary = re.sub(r"Query/args:.*?\n", "", body, count=1, flags=re.DOTALL).strip()
        entries = _parse_web_search_summary(summary)
        if entries:
            sections.append(
                {"label": label, "query": query or label, "entries": entries}
            )
    return sections


def synthesize_preflight_reply(user_message: str, preflight_context: str) -> str:
    """Deterministic, user-facing markdown from auto web_search results."""
    ctx = (preflight_context or "").strip()
    if not ctx or "web_search" not in ctx:
        return ""

    loc = _location_hint(user_message)
    sections = _extract_preflight_search_sections(ctx)
    if not sections:
        return ""

    title = f"Lead research: {loc}" if loc else "Lead research results"
    parts: List[str] = [
        f"## {title}",
        "",
        "Results below are from **live web search**. Google Business Profile quality, "
        "social presence, and email addresses must be confirmed on each site — search "
        "snippets alone are not sufficient for outreach.",
        "",
    ]

    seen_urls: set[str] = set()
    rank = 0
    for section in sections:
        query = str(section.get("query") or "").strip()
        if query:
            parts.append(f"### Search: {query}")
            parts.append("")
        parts.append("| # | Business | Website | Notes |")
        parts.append("|---:|---|---|---|")
        for entry in section.get("entries") or []:
            url = str(entry.get("url") or "").strip()
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            rank += 1
            name = str(entry.get("title") or "—").replace("|", "\\|")
            link = f"[{url}]({url})" if url else "—"
            note = str(entry.get("note") or "—").replace("|", "\\|")[:200]
            parts.append(f"| {rank} | {name} | {link} | {note} |")
        parts.append("")

    parts.extend(
        [
            "### Recommended next steps",
            "",
            "1. Shortlist 3–5 businesses from the table.",
            "2. Ask me to **extract contact email** from a specific URL (e.g. "
            '*"Get the email from https://example.com"*).',
            "3. Ask me to **review Google reviews / social links** for a named business "
            "before you send outreach.",
            "",
            "*I can run deeper checks with `web_extract` or the browser when you name a target.*",
        ]
    )
    return "\n".join(parts)


def build_augmented_prompt(
    user_message: str, preflight_context: str
) -> Tuple[str, str]:
    """Return (system_addon, user_message) with preflight context applied."""
    intents = detect_intents(user_message)
    intent_line = ", ".join(intents) if intents else "general"
    system_addon = (
        f"\n\n## Detected intent: {intent_line}\n"
        "You MUST ground your answer in the live tool results below when present. "
        "For lead lists, include only businesses supported by search results; "
        "mark gaps honestly (e.g. email not found in sources).\n"
    )
    if preflight_context:
        system_addon += "\n" + preflight_context
    return system_addon, user_message
