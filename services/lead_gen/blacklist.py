"""Global outreach blacklist (cold-cli pattern) — emails and domains."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Set

from hermes_constants import get_hermes_home

_EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+)$")


def _blacklist_path() -> Path:
    p = get_hermes_home() / "outreach" / "blacklist.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load() -> Dict[str, List[str]]:
    path = _blacklist_path()
    if not path.is_file():
        return {"emails": [], "domains": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"emails": [], "domains": []}
    return {
        "emails": [e.lower().strip() for e in data.get("emails") or [] if e],
        "domains": [d.lower().strip().lstrip("@") for d in data.get("domains") or [] if d],
    }


def _save(data: Dict[str, List[str]]) -> None:
    path = _blacklist_path()
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_blacklist() -> Dict[str, List[str]]:
    return _load()


def add_to_blacklist(
    *,
    email: Optional[str] = None,
    domain: Optional[str] = None,
) -> Dict[str, List[str]]:
    data = _load()
    if email:
        e = email.strip().lower()
        if e and e not in data["emails"]:
            data["emails"].append(e)
    if domain:
        d = domain.strip().lower().lstrip("@")
        if d and d not in data["domains"]:
            data["domains"].append(d)
    _save(data)
    return data


def remove_from_blacklist(
    *,
    email: Optional[str] = None,
    domain: Optional[str] = None,
) -> Dict[str, List[str]]:
    data = _load()
    if email:
        e = email.strip().lower()
        data["emails"] = [x for x in data["emails"] if x != e]
    if domain:
        d = domain.strip().lower().lstrip("@")
        data["domains"] = [x for x in data["domains"] if x != d]
    _save(data)
    return data


def _domain_of(email: str) -> Optional[str]:
    m = _EMAIL_RE.match((email or "").strip().lower())
    return m.group(1) if m else None


def is_blacklisted(email: Optional[str] = None, domain: Optional[str] = None) -> bool:
    data = _load()
    emails: Set[str] = set(data["emails"])
    domains: Set[str] = set(data["domains"])
    if email:
        e = email.strip().lower()
        if e in emails:
            return True
        dom = _domain_of(e)
        if dom and dom in domains:
            return True
    if domain:
        d = domain.strip().lower().lstrip("@")
        if d in domains:
            return True
    return False
