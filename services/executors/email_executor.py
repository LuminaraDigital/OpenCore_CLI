"""Email send executor with rate limiting."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.approval_models import ExecutionResult
from services.email.luminara_branded_email import prepare_branded_email
from services.lead_gen.send_log import append_send_record

logger = logging.getLogger(__name__)

MAX_PER_DAY = 50
MAX_PER_HOUR = 10


def _rate_path() -> Path:
    return get_hermes_home() / "governance" / "email_send_log.json"


def _load_sends() -> List[str]:
    path = _rate_path()
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("timestamps", []))
    except (json.JSONDecodeError, OSError):
        return []


def _save_sends(timestamps: List[str]) -> None:
    path = _rate_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"timestamps": timestamps[-200:]}), encoding="utf-8")


def _check_rate_limit() -> Optional[str]:
    now = datetime.now(timezone.utc)
    stamps = []
    for raw in _load_sends():
        try:
            stamps.append(datetime.fromisoformat(raw.replace("Z", "+00:00")))
        except ValueError:
            continue
    hour_ago = now - timedelta(hours=1)
    day_ago = now - timedelta(days=1)
    hour_count = sum(1 for t in stamps if t >= hour_ago)
    day_count = sum(1 for t in stamps if t >= day_ago)
    if hour_count >= MAX_PER_HOUR:
        return f"Hourly email cap reached ({MAX_PER_HOUR}/hour)."
    if day_count >= MAX_PER_DAY:
        return f"Daily email cap reached ({MAX_PER_DAY}/day)."
    return None


def _record_send() -> None:
    stamps = _load_sends()
    stamps.append(datetime.now(timezone.utc).isoformat())
    _save_sends(stamps)


class EmailExecutor:
    def send_single_email(
        self,
        to: str,
        subject: str,
        body: str,
        *,
        from_name: Optional[str] = None,
        reply_to: Optional[str] = None,
        lead_id: Optional[str] = None,
        profile_id: Optional[str] = None,
        approval_id: Optional[str] = None,
        sequence_step: Optional[int] = None,
        email_template_id: Optional[str] = None,
        draft_struct: Optional[Dict[str, Any]] = None,
        business_name: str = "",
    ) -> ExecutionResult:
        limit_err = _check_rate_limit()
        if limit_err:
            return ExecutionResult(success=False, error=limit_err)
        if not to or not body:
            return ExecutionResult(success=False, error="Recipient and body are required.")

        plain_body, html_body = prepare_branded_email(
            body,
            template_id=email_template_id or "outreach_3d",
            draft_struct=draft_struct,
            business_name=business_name,
            cta_label=(draft_struct or {}).get("cta") if draft_struct else None,
            cta_url=(draft_struct or {}).get("cta_url") if draft_struct else None,
        )
        try:
            from services.lead_gen.outreach_tracking import (
                inject_tracking,
                make_token,
                tracking_base_url,
                tracking_enabled,
            )

            base = tracking_base_url()
            if tracking_enabled() and base and lead_id:
                token = make_token(
                    lead_id=lead_id,
                    profile_id=profile_id or "default",
                    step_index=sequence_step or 1,
                    approval_id=approval_id,
                )
                html_body = inject_tracking(html_body, token=token, base_url=base)
        except Exception as exc:
            logger.debug("Tracking injection skipped: %s", exc)
        try:
            from services.lead_gen.gmail_imap import apply_gmail_app_password_env

            apply_gmail_app_password_env()
        except Exception:
            pass

        resend_key = os.environ.get("RESEND_API_KEY", "").strip()
        sendgrid_key = os.environ.get("SENDGRID_API_KEY", "").strip()
        smtp_host = os.environ.get("SMTP_HOST", "").strip()

        if resend_key:
            detail = self._send_resend(
                to, subject, plain_body, html_body, from_name, reply_to, resend_key
            )
        elif sendgrid_key:
            detail = self._send_sendgrid(
                to, subject, plain_body, html_body, from_name, reply_to, sendgrid_key
            )
        elif smtp_host:
            detail = self._send_smtp(to, subject, plain_body, html_body, from_name, reply_to)
        else:
            detail = {
                "queued": True,
                "stub": True,
                "channel": "dry_run",
                "to": to,
                "subject": subject,
                "body_preview": plain_body[:200],
                "html_preview": html_body[:400],
                "branded": True,
                "from_name": from_name or "Luminara Digital",
            }
            logger.info("Email dry-run (no Resend/SendGrid/SMTP): %s", to)

        _record_send()
        channel = detail.get("channel", "dry_run")
        append_send_record(
            to=to,
            subject=subject,
            channel=channel,
            lead_id=lead_id,
            profile_id=profile_id,
            approval_id=approval_id,
            sequence_step=sequence_step,
            branded=True,
            success=True,
        )
        return ExecutionResult(success=True, detail=detail)

    @staticmethod
    def _from_email() -> str:
        for key in (
            "LUMINARA_GMAIL_ADDRESS",
            "RESEND_FROM_EMAIL",
            "SENDGRID_FROM_EMAIL",
            "SMTP_FROM",
        ):
            val = os.environ.get(key, "").strip()
            if val:
                return val
        return "hello@luminaradigital.io"

    def _send_resend(
        self,
        to: str,
        subject: str,
        plain_body: str,
        html_body: str,
        from_name: Optional[str],
        reply_to: Optional[str],
        api_key: str,
    ) -> Dict[str, Any]:
        import httpx

        from_email = self._from_email()
        sender = f"{from_name or 'Luminara Digital'} <{from_email}>"
        payload: Dict[str, Any] = {
            "from": sender,
            "to": [to],
            "subject": subject,
            "html": html_body,
            "text": plain_body,
        }
        if reply_to:
            payload["reply_to"] = reply_to
        r = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30.0,
        )
        r.raise_for_status()
        data = r.json() if r.content else {}
        return {"channel": "resend", "id": data.get("id"), "status_code": r.status_code}

    def send_bulk_emails(self, email_list: List[Dict[str, Any]]) -> ExecutionResult:
        if len(email_list) > MAX_PER_DAY:
            return ExecutionResult(
                success=False,
                error=f"Bulk send exceeds daily cap ({len(email_list)} > {MAX_PER_DAY}).",
            )
        sent = 0
        errors: List[str] = []
        for item in email_list:
            result = self.send_single_email(
                to=item.get("to", ""),
                subject=item.get("subject", ""),
                body=item.get("body", ""),
                from_name=item.get("from_name"),
                reply_to=item.get("reply_to"),
            )
            if result.success:
                sent += 1
            else:
                errors.append(result.error or "unknown")
        return ExecutionResult(
            success=not errors,
            detail={"sent": sent, "total": len(email_list), "errors": errors},
            error="; ".join(errors) if errors else None,
        )

    def _send_sendgrid(
        self,
        to: str,
        subject: str,
        plain_body: str,
        html_body: str,
        from_name: Optional[str],
        reply_to: Optional[str],
        api_key: str,
    ) -> Dict[str, Any]:
        import httpx

        from_email = self._from_email()
        payload = {
            "personalizations": [{"to": [{"email": to}]}],
            "from": {"email": from_email, "name": from_name or "Luminara Digital"},
            "subject": subject,
            "content": [
                {"type": "text/plain", "value": plain_body},
                {"type": "text/html", "value": html_body},
            ],
        }
        if reply_to:
            payload["reply_to"] = {"email": reply_to}
        r = httpx.post(
            "https://api.sendgrid.com/v3/mail/send",
            headers={"Authorization": f"Bearer {api_key}"},
            json=payload,
            timeout=30.0,
        )
        r.raise_for_status()
        return {"channel": "sendgrid", "status_code": r.status_code}

    def _send_smtp(
        self,
        to: str,
        subject: str,
        plain_body: str,
        html_body: str,
        from_name: Optional[str],
        reply_to: Optional[str],
    ) -> Dict[str, Any]:
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText

        host = os.environ["SMTP_HOST"]
        port = int(os.environ.get("SMTP_PORT", "587"))
        user = os.environ.get("SMTP_USER", "")
        password = os.environ.get("SMTP_PASSWORD", "")
        from_email = os.environ.get("SMTP_FROM", user or "noreply@localhost")

        msg = MIMEMultipart("alternative")
        msg.attach(MIMEText(plain_body, "plain", "utf-8"))
        msg.attach(MIMEText(html_body, "html", "utf-8"))
        msg["Subject"] = subject
        msg["From"] = f"{from_name} <{from_email}>" if from_name else from_email
        msg["To"] = to
        if reply_to:
            msg["Reply-To"] = reply_to

        with smtplib.SMTP(host, port, timeout=30) as server:
            server.starttls()
            if user and password:
                server.login(user, password)
            server.send_message(msg)
        return {"channel": "smtp", "host": host}
