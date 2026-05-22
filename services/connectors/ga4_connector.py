"""Google Analytics 4 connector."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from services.connectors.base_connector import BaseConnector
from services.connectors.fixtures.demo_ga4 import DEMO_GA4

logger = logging.getLogger(__name__)

GA4_SCOPE = "https://www.googleapis.com/auth/analytics.readonly"


class GA4Connector(BaseConnector):
    connector_type = "ga4"

    def test_connection(self) -> bool:
        creds = self.credentials or {}
        return bool(creds.get("property_id") and (creds.get("refresh_token") or creds.get("access_token")))

    def fixture_data(self) -> Dict[str, Any]:
        return dict(DEMO_GA4)

    def fetch_live_data(self) -> Dict[str, Any]:
        creds = self.credentials or {}
        property_id = creds.get("property_id")
        if not property_id:
            raise ValueError("GA4 property_id required in credentials")

        try:
            from google.analytics.data_v1beta import BetaAnalyticsDataClient
            from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
            from google.oauth2.credentials import Credentials
        except ImportError as exc:
            raise RuntimeError(
                "Install GA4 dependencies: pip install -e \".[desktop-backend]\" "
                "or pip install google-analytics-data google-auth"
            ) from exc

        token = creds.get("access_token")
        refresh = creds.get("refresh_token")
        client_id = creds.get("client_id")
        client_secret = creds.get("client_secret")
        if not token and not refresh:
            raise ValueError("GA4 OAuth tokens missing")

        oauth = Credentials(
            token=token,
            refresh_token=refresh,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret,
        )
        client = BetaAnalyticsDataClient(credentials=oauth)
        prop = f"properties/{property_id}"

        def run_report(dimensions: List[str], metrics: List[str], start: str, end: str) -> list:
            request = RunReportRequest(
                property=prop,
                dimensions=[Dimension(name=d) for d in dimensions],
                metrics=[Metric(name=m) for m in metrics],
                date_ranges=[DateRange(start_date=start, end_date=end)],
            )
            response = client.run_report(request)
            rows = []
            for row in response.rows:
                entry = {}
                for i, d in enumerate(dimensions):
                    entry[d] = row.dimension_values[i].value
                for i, m in enumerate(metrics):
                    entry[m] = row.metric_values[i].value
                rows.append(entry)
            return rows

        daily = run_report(
            ["date"],
            ["sessions", "totalUsers", "newUsers", "conversions"],
            "30daysAgo",
            "yesterday",
        )
        source_medium = run_report(
            ["sessionSourceMedium"],
            ["sessions"],
            "30daysAgo",
            "yesterday",
        )
        landing = run_report(
            ["landingPage"],
            ["sessions", "conversions"],
            "30daysAgo",
            "yesterday",
        )
        landing_sorted = sorted(landing, key=lambda r: int(float(r.get("sessions", 0))), reverse=True)[:20]

        current_week = run_report([], ["sessions", "totalUsers", "conversions"], "7daysAgo", "yesterday")
        prior_week = run_report([], ["sessions", "totalUsers", "conversions"], "14daysAgo", "8daysAgo")

        def _sum_metric(rows: list, key: str) -> float:
            return sum(float(r.get(key, 0)) for r in rows)

        cur_s = _sum_metric(current_week, "sessions")
        prev_s = _sum_metric(prior_week, "sessions")
        wow = ((cur_s - prev_s) / prev_s * 100) if prev_s else 0

        return {
            "sessions": {"current": cur_s, "previous": prev_s, "wow_change": round(wow, 1)},
            "users": {
                "current": _sum_metric(current_week, "totalUsers"),
                "previous": _sum_metric(prior_week, "totalUsers"),
            },
            "daily": daily,
            "source_medium": source_medium,
            "top_landing_pages": landing_sorted,
            "conversions_by_event": run_report(
                ["eventName"], ["conversions"], "30daysAgo", "yesterday"
            ),
        }
