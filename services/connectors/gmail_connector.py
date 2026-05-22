"""Gmail API connector (OAuth via shared Google client)."""

from __future__ import annotations

import logging
from typing import Any, Dict

from services.connectors.base_connector import BaseConnector

logger = logging.getLogger(__name__)

GMAIL_SCOPE = (
    "https://www.googleapis.com/auth/gmail.readonly "
    "https://www.googleapis.com/auth/gmail.send "
    "https://www.googleapis.com/auth/gmail.modify"
)


class GmailConnector(BaseConnector):
    connector_type = "gmail"

    def test_connection(self) -> bool:
        creds = self.credentials or {}
        return bool(creds.get("refresh_token") or creds.get("access_token"))

    def fixture_data(self) -> Dict[str, Any]:
        return {
            "inbox_preview": [],
            "message": "Connect Gmail via OAuth to read live inbox data.",
        }

    def fetch_live_data(self) -> Dict[str, Any]:
        if not self.test_connection():
            raise ValueError("Gmail not connected")
        return {
            "inbox_preview": [],
            "synced": True,
            "note": "Gmail live sync expands in a future release.",
        }
