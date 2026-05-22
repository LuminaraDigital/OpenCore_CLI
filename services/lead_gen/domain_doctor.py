"""Domain deliverability checks (cold-cli doctor pattern) via DNS-over-HTTPS."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import httpx

_DNS_API = "https://dns.google/resolve"
_EMAIL_RE = re.compile(r"^[^@\s]+@([^@\s]+)$")


def _domain_from_email(email: str) -> Optional[str]:
    m = _EMAIL_RE.match((email or "").strip().lower())
    return m.group(1) if m else None


def _dns_query(name: str, rtype: int, *, timeout: float = 8.0) -> List[str]:
    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.get(_DNS_API, params={"name": name, "type": str(rtype)})
            r.raise_for_status()
            data = r.json()
    except Exception:
        return []
    answers: List[str] = []
    for ans in data.get("Answer") or []:
        raw = str(ans.get("data") or "")
        if rtype == 15:  # MX — "10 mail.example.com."
            parts = raw.split()
            answers.append(parts[-1].rstrip(".") if parts else raw.rstrip("."))
        elif rtype == 16:  # TXT — quoted strings
            answers.append(raw.strip('"'))
        else:
            answers.append(raw)
    return answers


def _has_spf(txt_records: List[str]) -> bool:
    return any(r.lower().startswith("v=spf1") for r in txt_records)


def _has_dmarc(txt_records: List[str]) -> bool:
    return any(r.lower().startswith("v=dmarc1") for r in txt_records)


def _dkim_selectors(domain: str) -> List[str]:
    common = ("default", "google", "selector1", "selector2", "k1", "s1", "mail")
    found: List[str] = []
    for sel in common:
        host = f"{sel}._domainkey.{domain}"
        txts = _dns_query(host, 16)
        if any("v=dkim1" in t.lower() for t in txts):
            found.append(sel)
    return found


def check_domain(domain: str) -> Dict[str, Any]:
    """MX + SPF + DMARC + common DKIM selectors."""
    domain = (domain or "").strip().lower().rstrip(".")
    if not domain or "." not in domain:
        return {"domain": domain, "ok": False, "error": "invalid_domain"}

    mx = _dns_query(domain, 15)
    root_txt = _dns_query(domain, 16)
    dmarc_txt = _dns_query(f"_dmarc.{domain}", 16)
    all_txt = root_txt + dmarc_txt
    dkim = _dkim_selectors(domain)

    checks = {
        "mx": {"ok": bool(mx), "records": mx[:5]},
        "spf": {"ok": _has_spf(root_txt), "hint": "Add SPF TXT at root if missing"},
        "dmarc": {"ok": _has_dmarc(dmarc_txt), "hint": "Add _dmarc TXT record"},
        "dkim": {"ok": bool(dkim), "selectors": dkim},
    }
    score = sum(1 for c in ("mx", "spf", "dmarc", "dkim") if checks[c]["ok"])
    grade = "A" if score == 4 else "B" if score == 3 else "C" if score == 2 else "D"
    return {
        "domain": domain,
        "ok": checks["mx"]["ok"],
        "grade": grade,
        "checks": checks,
        "recommendations": [
            checks[k]["hint"]
            for k in ("spf", "dmarc")
            if k in checks and not checks[k]["ok"] and checks[k].get("hint")
        ],
    }


def check_sender_email(email: str) -> Dict[str, Any]:
    domain = _domain_from_email(email)
    if not domain:
        return {"email": email, "ok": False, "error": "invalid_email"}
    report = check_domain(domain)
    report["email"] = email
    return report
