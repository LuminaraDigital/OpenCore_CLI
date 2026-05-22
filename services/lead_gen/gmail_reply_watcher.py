"""Poll Gmail for replies to outreach leads and auto stop sequences."""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from hermes_constants import get_hermes_home

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"<([^>]+)>|([^\s<>]+@[^\s<>]+)")


def _state_path() -> Path:
    p = get_hermes_home() / "outreach" / "gmail_watch_state.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_state() -> Dict[str, Any]:
    path = _state_path()
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def _save_state(data: Dict[str, Any]) -> None:
    _state_path().write_text(json.dumps(data, indent=2), encoding="utf-8")


def _refresh_access_token(creds: Dict[str, Any]) -> str:
    refresh = creds.get("refresh_token")
    client_id = creds.get("client_id") or os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = creds.get("client_secret") or os.environ.get(
        "GOOGLE_OAUTH_CLIENT_SECRET"
    )
    if not refresh or not client_id or not client_secret:
        raise ValueError("Gmail OAuth tokens incomplete")
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": refresh,
                "grant_type": "refresh_token",
            },
        )
        resp.raise_for_status()
        data = resp.json()
    token = data.get("access_token")
    if not token:
        raise ValueError("No access_token from Google")
    return str(token)


def _extract_email(header_value: str) -> Optional[str]:
    for m in _EMAIL_RE.finditer(header_value or ""):
        addr = (m.group(1) or m.group(2) or "").strip().lower()
        if "@" in addr:
            return addr
    return None


def _gmail_headers(token: str, message_id: str) -> Dict[str, str]:
    url = f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{message_id}"
    params = {"format": "metadata", "metadataHeaders": "From,Subject,In-Reply-To"}
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)
        resp.raise_for_status()
        payload = resp.json()
    headers: Dict[str, str] = {}
    for h in payload.get("payload", {}).get("headers") or []:
        name = str(h.get("name") or "").lower()
        if name in ("from", "subject", "in-reply-to"):
            headers[name] = str(h.get("value") or "")
    return headers


def _list_recent_inbox(token: str, *, max_results: int = 25) -> List[str]:
    q = os.environ.get(
        "LUMINARA_GMAIL_REPLY_QUERY",
        "in:inbox newer_than:2d -from:me",
    )
    url = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
    with httpx.Client(timeout=30.0) as client:
        resp = client.get(
            url,
            headers={"Authorization": f"Bearer {token}"},
            params={"q": q, "maxResults": max_results},
        )
        resp.raise_for_status()
        data = resp.json()
    return [str(m.get("id")) for m in data.get("messages") or [] if m.get("id")]


def poll_gmail_replies_imap(
    profile_id: str,
    *,
    apply_reply_fn,
    list_leads_fn,
) -> Dict[str, Any]:
    """IMAP + app password path (any user with LUMINARA_GMAIL_* in Settings)."""
    from services.lead_gen.gmail_imap import (
        apply_gmail_app_password_env,
        gmail_app_password_configured,
        list_recent_inbox_senders,
    )

    try:
        from app.env_loader import load_home_env

        load_home_env(override=True)
    except Exception:
        pass
    apply_gmail_app_password_env()
    if not gmail_app_password_configured():
        return {"ok": False, "skipped": "gmail_app_password_not_configured", "matched": 0}

    state = _load_state()
    seen: set[str] = set(state.get("processed_imap_uids") or [])
    leads = list_leads_fn(profile_id)
    email_to_lead: Dict[str, str] = {}
    for lead in leads:
        from services.lead_gen.lead_metadata import parse_lead_meta

        meta = parse_lead_meta(getattr(lead, "research_notes", None) or "")
        em = str(meta.get("email") or "").strip().lower()
        if em:
            email_to_lead[em] = lead.id

    matched = 0
    processed: List[str] = []
    try:
        for uid, sender in list_recent_inbox_senders(max_messages=40):
            if uid in seen:
                continue
            processed.append(uid)
            if sender not in email_to_lead:
                continue
            lead_id = email_to_lead[sender]
            try:
                apply_reply_fn(lead_id, sender=sender, message_id=uid)
                matched += 1
            except Exception as exc:
                logger.warning("IMAP reply apply failed for %s: %s", lead_id, exc)
    except Exception as exc:
        return {"ok": False, "error": str(exc), "mode": "imap", "matched": matched}

    seen.update(processed)
    state["processed_imap_uids"] = sorted(seen)[-500:]
    state["last_imap_poll_at"] = datetime.now(timezone.utc).isoformat()
    _save_state(state)
    return {
        "ok": True,
        "mode": "imap",
        "matched": matched,
        "scanned": len(processed),
    }


def poll_gmail_replies(
    profile_id: str,
    *,
    apply_reply_fn,
    list_leads_fn,
) -> Dict[str, Any]:
    """
    Match inbox senders to lead emails; call ``apply_reply_fn(lead_id)`` per hit.

    Prefers IMAP app password when configured; otherwise Gmail OAuth API.
    """
    from services.lead_gen.gmail_imap import (
        apply_gmail_app_password_env,
        gmail_app_password_configured,
    )

    try:
        from app.env_loader import load_home_env

        load_home_env(override=True)
    except Exception:
        pass
    apply_gmail_app_password_env()
    if gmail_app_password_configured():
        return poll_gmail_replies_imap(
            profile_id, apply_reply_fn=apply_reply_fn, list_leads_fn=list_leads_fn
        )

    from services.connectors.credentials import load_credentials

    creds = load_credentials(profile_id, "gmail") or {}
    if not creds.get("refresh_token") and not creds.get("access_token"):
        return {
            "ok": False,
            "skipped": "gmail_not_connected",
            "hint": "Settings → Gmail app password, or Connectors → Gmail OAuth",
            "matched": 0,
        }

    try:
        token = _refresh_access_token(creds)
    except Exception as exc:
        logger.warning("Gmail token refresh failed: %s", exc)
        return {"ok": False, "error": str(exc), "matched": 0}

    state = _load_state()
    seen: set[str] = set(state.get("processed_message_ids") or [])
    leads = list_leads_fn(profile_id)
    email_to_lead: Dict[str, str] = {}
    for lead in leads:
        from services.lead_gen.lead_metadata import parse_lead_meta

        meta = parse_lead_meta(getattr(lead, "research_notes", None) or "")
        em = str(meta.get("email") or "").strip().lower()
        if em:
            email_to_lead[em] = lead.id

    matched = 0
    processed: List[str] = []
    for mid in _list_recent_inbox(token):
        if mid in seen:
            continue
        try:
            headers = _gmail_headers(token, mid)
        except Exception:
            continue
        sender = _extract_email(headers.get("from", ""))
        if not sender or sender not in email_to_lead:
            processed.append(mid)
            continue
        lead_id = email_to_lead[sender]
        try:
            apply_reply_fn(lead_id, sender=sender, message_id=mid)
            matched += 1
        except Exception as exc:
            logger.warning("Reply apply failed for %s: %s", lead_id, exc)
        processed.append(mid)

    seen.update(processed)
    state["processed_message_ids"] = sorted(seen)[-500:]
    state["last_poll_at"] = datetime.now(timezone.utc).isoformat()
    _save_state(state)
    return {"ok": True, "matched": matched, "scanned": len(processed)}
