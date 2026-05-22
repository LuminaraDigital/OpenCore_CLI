"""Template rendering with {{placeholders}} and validation (cold-cli sequences)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from services.lead_gen.industry_templates import render_template_text

_PLACEHOLDER_RE = re.compile(r"\{\{([a-zA-Z_][a-zA-Z0-9_]*)\}\}")
_LEGACY_RE = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def extract_placeholders(template: str) -> List[str]:
    found: Set[str] = set()
    for m in _PLACEHOLDER_RE.finditer(template or ""):
        found.add(m.group(1))
    for m in _LEGACY_RE.finditer(template or ""):
        found.add(m.group(1))
    return sorted(found)


def build_context(
    *,
    business_name: str = "",
    industry: str = "",
    location: str = "",
    email: str = "",
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    ctx = {
        "business_name": business_name or "your business",
        "industry": industry or "your industry",
        "location": location or "your area",
        "email": email or "",
        "first_name": (business_name or "there").split()[0],
    }
    if meta:
        for k, v in meta.items():
            if isinstance(v, (str, int, float)) and k not in ctx:
                ctx[k] = str(v)
    return ctx


def render_with_placeholders(
    template: str,
    *,
    business_name: str = "",
    industry: str = "",
    location: str = "",
    email: str = "",
    meta: Optional[Dict[str, Any]] = None,
) -> str:
    """Support {{key}} and legacy {business_name} tokens."""
    ctx = build_context(
        business_name=business_name,
        industry=industry,
        location=location,
        email=email,
        meta=meta,
    )
    text = render_template_text(
        template, business_name=business_name, industry=industry, location=location
    )

    def _sub_double(m: re.Match) -> str:
        key = m.group(1)
        return ctx.get(key, m.group(0))

    text = _PLACEHOLDER_RE.sub(_sub_double, text)

    def _sub_single(m: re.Match) -> str:
        key = m.group(1)
        if key in ("business_name", "industry", "location"):
            return m.group(0)
        return ctx.get(key, m.group(0))

    return _LEGACY_RE.sub(_sub_single, text)


def validate_template(
    template: str,
    *,
    required: Optional[List[str]] = None,
) -> Dict[str, Any]:
    placeholders = extract_placeholders(template)
    required_set = set(required or [])
    missing = sorted(required_set - set(placeholders))
    unknown = [p for p in placeholders if p not in build_context(meta={}) and p not in required_set]
    return {
        "valid": not missing,
        "placeholders": placeholders,
        "missing_required": missing,
        "unknown_placeholders": unknown,
    }
