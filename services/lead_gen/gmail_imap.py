"""Gmail via IMAP + app password (no OAuth) — send/reply watch for any user."""

from __future__ import annotations

import email
import imaplib
import logging
import os
import re
from email.header import decode_header
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"<([^>]+)>|([^\s<>]+@[^\s<>]+)")

GMAIL_IMAP_HOST = "imap.gmail.com"
GMAIL_IMAP_PORT = 993
GMAIL_SMTP_HOST = "smtp.gmail.com"
GMAIL_SMTP_PORT = "587"


def normalize_app_password(raw: str) -> str:
    """Google displays app passwords in groups; IMAP expects no spaces."""
    return (raw or "").replace(" ", "").strip()


def gmail_app_password_configured() -> bool:
    addr = (
        os.environ.get("LUMINARA_GMAIL_ADDRESS", "").strip()
        or os.environ.get("EMAIL_ADDRESS", "").strip()
    )
    pwd = normalize_app_password(
        os.environ.get("LUMINARA_GMAIL_APP_PASSWORD", "")
        or os.environ.get("EMAIL_PASSWORD", "")
    )
    return bool(addr and pwd and "@" in addr)


def apply_gmail_app_password_env(*, override: bool = True) -> int:
    """
    Bridge LUMINARA_GMAIL_* → SMTP_* / EMAIL_* for EmailExecutor and IMAP poll.
    Returns count of keys set.
    """
    if not gmail_app_password_configured():
        return 0
    addr = (
        os.environ.get("LUMINARA_GMAIL_ADDRESS", "").strip()
        or os.environ.get("EMAIL_ADDRESS", "").strip()
    )
    pwd = normalize_app_password(
        os.environ.get("LUMINARA_GMAIL_APP_PASSWORD", "")
        or os.environ.get("EMAIL_PASSWORD", "")
    )
    mapping = {
        "LUMINARA_GMAIL_ADDRESS": addr,
        "LUMINARA_GMAIL_APP_PASSWORD": pwd,
        "SMTP_HOST": GMAIL_SMTP_HOST,
        "SMTP_PORT": GMAIL_SMTP_PORT,
        "SMTP_USER": addr,
        "SMTP_PASSWORD": pwd,
        "SMTP_FROM": addr,
        "EMAIL_ADDRESS": addr,
        "EMAIL_PASSWORD": pwd,
        "EMAIL_IMAP_HOST": GMAIL_IMAP_HOST,
        "EMAIL_IMAP_PORT": str(GMAIL_IMAP_PORT),
        "EMAIL_SMTP_HOST": GMAIL_SMTP_HOST,
        "EMAIL_SMTP_PORT": GMAIL_SMTP_PORT,
    }
    n = 0
    for key, val in mapping.items():
        if val and (override or not os.environ.get(key)):
            os.environ[key] = val
            n += 1
    return n


def _decode_header_value(raw: str) -> str:
    parts: List[str] = []
    for chunk, enc in decode_header(raw or ""):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(enc or "utf-8", errors="replace"))
        else:
            parts.append(str(chunk))
    return "".join(parts)


def extract_sender_email(header_value: str) -> Optional[str]:
    for m in _EMAIL_RE.finditer(header_value or ""):
        addr = (m.group(1) or m.group(2) or "").strip().lower()
        if "@" in addr:
            return addr
    return None


def imap_connect() -> imaplib.IMAP4_SSL:
    addr = os.environ.get("LUMINARA_GMAIL_ADDRESS") or os.environ.get("EMAIL_ADDRESS")
    pwd = normalize_app_password(
        os.environ.get("LUMINARA_GMAIL_APP_PASSWORD")
        or os.environ.get("EMAIL_PASSWORD", "")
    )
    if not addr or not pwd:
        raise ValueError("Gmail address and app password required")
    client = imaplib.IMAP4_SSL(GMAIL_IMAP_HOST, GMAIL_IMAP_PORT)
    client.login(addr, pwd)
    return client


def test_imap_connection() -> Dict[str, Any]:
    """Verify IMAP login (Settings diagnostics)."""
    try:
        client = imap_connect()
        client.select("INBOX")
        _, data = client.search(None, "UNSEEN")
        unseen = len((data[0] or b"").split()) if data and data[0] else 0
        client.logout()
        return {"ok": True, "unseen": unseen, "mailbox": "INBOX"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def list_recent_inbox_senders(
    *,
    max_messages: int = 30,
    query_unseen_only: bool = True,
) -> List[Tuple[str, str]]:
    """
    Return list of (message_id, from_email) for recent inbox messages.
    """
    client = imap_connect()
    try:
        client.select("INBOX")
        criterion = "UNSEEN" if query_unseen_only else "ALL"
        _, data = client.search(None, criterion)
        if not data or not data[0]:
            return []
        ids = data[0].split()
        ids = ids[-max_messages:]
        out: List[Tuple[str, str]] = []
        for mid in reversed(ids):
            _, msg_data = client.fetch(mid, "(RFC822.HEADER)")
            if not msg_data or not msg_data[0]:
                continue
            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)
            from_hdr = _decode_header_value(msg.get("From", ""))
            sender = extract_sender_email(from_hdr)
            if sender:
                out.append((mid.decode() if isinstance(mid, bytes) else str(mid), sender))
        return out
    finally:
        try:
            client.logout()
        except Exception:
            pass
