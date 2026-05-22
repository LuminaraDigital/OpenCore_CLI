"""Email marketing connector (Mailchimp + ActiveCampaign)."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List

import httpx

from services.connectors.base_connector import BaseConnector
from services.connectors.fixtures.demo_email import DEMO_EMAIL

logger = logging.getLogger(__name__)


class EmailConnector(BaseConnector):
    connector_type = "email"

    def test_connection(self) -> bool:
        creds = self.credentials or {}
        platform = (creds.get("platform") or "Mailchimp").lower()
        if platform == "mailchimp":
            return bool(creds.get("api_key") or os.environ.get("MAILCHIMP_API_KEY"))
        if platform == "activecampaign":
            return bool(creds.get("api_key") and creds.get("api_url"))
        return False

    def fixture_data(self) -> Dict[str, Any]:
        return dict(DEMO_EMAIL)

    def fetch_live_data(self) -> Dict[str, Any]:
        creds = self.credentials or {}
        platform = (creds.get("platform") or "Mailchimp").lower()
        if platform == "activecampaign":
            return self._fetch_activecampaign(creds)
        return self._fetch_mailchimp(creds)

    def _fetch_mailchimp(self, creds: Dict[str, Any]) -> Dict[str, Any]:
        api_key = creds.get("api_key") or os.environ.get("MAILCHIMP_API_KEY")
        if not api_key:
            raise ValueError("Mailchimp API key required")
        dc = api_key.split("-")[-1]
        base = f"https://{dc}.api.mailchimp.com/3.0"
        headers = {"Authorization": f"Bearer {api_key}"}

        with httpx.Client(timeout=30.0) as client:
            campaigns_resp = client.get(
                f"{base}/campaigns",
                params={"count": 10, "sort_field": "send_time", "sort_dir": "DESC"},
                headers=headers,
            )
            campaigns_resp.raise_for_status()
            campaigns_raw = campaigns_resp.json().get("campaigns", [])

        campaigns = []
        subjects = []
        for c in campaigns_raw[:10]:
            report = c.get("report_summary", {})
            campaigns.append(
                {
                    "name": c.get("settings", {}).get("subject_line", c.get("id")),
                    "sent": report.get("emails_sent", 0),
                    "opens": report.get("opens", 0),
                    "clicks": report.get("clicks", 0),
                    "unsubscribes": report.get("unsubscribed", 0),
                }
            )
            subj = c.get("settings", {}).get("subject_line")
            if subj:
                subjects.append(subj)

        return {
            "platform": "Mailchimp",
            "campaigns": campaigns,
            "top_subject_lines": subjects[:5],
            "list_health": {"total_subscribers": creds.get("list_size", 0)},
        }

    def _fetch_activecampaign(self, creds: Dict[str, Any]) -> Dict[str, Any]:
        api_url = creds.get("api_url", "").rstrip("/")
        api_key = creds.get("api_key")
        if not api_url or not api_key:
            raise ValueError("ActiveCampaign api_url and api_key required")

        headers = {"Api-Token": api_key}
        with httpx.Client(timeout=30.0) as client:
            r = client.get(f"{api_url}/api/3/campaigns", headers=headers, params={"limit": 10})
            r.raise_for_status()
            raw = r.json().get("campaigns", [])

        campaigns = [
            {
                "name": c.get("name", ""),
                "sent": int(c.get("send_amt", 0)),
                "opens": int(c.get("opens", 0)),
                "clicks": int(c.get("linkclicks", 0)),
            }
            for c in raw
        ]
        return {"platform": "ActiveCampaign", "campaigns": campaigns}
