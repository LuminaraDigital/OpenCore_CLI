"""Google Search Console connector."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from services.connectors.base_connector import BaseConnector
from services.connectors.fixtures.demo_gsc import DEMO_GSC

logger = logging.getLogger(__name__)

GSC_SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


class SearchConsoleConnector(BaseConnector):
    connector_type = "gsc"

    def test_connection(self) -> bool:
        creds = self.credentials or {}
        return bool(creds.get("site_url") and (creds.get("refresh_token") or creds.get("access_token")))

    def fixture_data(self) -> Dict[str, Any]:
        return dict(DEMO_GSC)

    def fetch_live_data(self) -> Dict[str, Any]:
        creds = self.credentials or {}
        site_url = creds.get("site_url")
        if not site_url:
            raise ValueError("Search Console site_url required")

        try:
            from google.oauth2.credentials import Credentials
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise RuntimeError(
                "Install google-api-python-client and google-auth (opencore-cli[connectors])"
            ) from exc

        oauth = Credentials(
            token=creds.get("access_token"),
            refresh_token=creds.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=creds.get("client_id"),
            client_secret=creds.get("client_secret"),
        )
        service = build("searchconsole", "v1", credentials=oauth, cache_discovery=False)

        from datetime import date, timedelta

        end = date.today() - timedelta(days=3)
        start = end - timedelta(days=28)

        def query_report(dimensions: List[str], row_limit: int = 100) -> list:
            body = {
                "startDate": start.isoformat(),
                "endDate": end.isoformat(),
                "dimensions": dimensions,
                "rowLimit": row_limit,
            }
            resp = (
                service.searchanalytics()
                .query(siteUrl=site_url, body=body)
                .execute()
            )
            rows = []
            for row in resp.get("rows", []):
                keys = row.get("keys", [])
                entry = {
                    "impressions": row.get("impressions", 0),
                    "clicks": row.get("clicks", 0),
                    "ctr": row.get("ctr", 0),
                    "position": row.get("position", 0),
                }
                if dimensions == ["query"]:
                    entry["query"] = keys[0] if keys else ""
                elif dimensions == ["page"]:
                    entry["page"] = keys[0] if keys else ""
                rows.append(entry)
            return rows

        queries = query_report(["query"], 100)
        pages = query_report(["page"], 50)
        opportunities = [
            q
            for q in queries
            if 4 <= float(q.get("position", 99)) <= 10 and int(q.get("impressions", 0)) > 500
        ]

        return {
            "queries": queries,
            "top_pages": pages,
            "opportunity_queries": opportunities,
            "impressions_total": {
                "current": sum(int(q.get("impressions", 0)) for q in queries)
            },
        }
