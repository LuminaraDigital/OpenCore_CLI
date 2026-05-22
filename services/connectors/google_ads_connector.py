"""Google Ads connector."""

from __future__ import annotations

import logging
from typing import Any, Dict

from services.connectors.base_connector import BaseConnector
from services.connectors.fixtures.demo_ads import DEMO_GOOGLE_ADS

logger = logging.getLogger(__name__)

ADS_SCOPE = "https://www.googleapis.com/auth/adwords"
WASTE_SPEND_THRESHOLD = 30.0


class GoogleAdsConnector(BaseConnector):
    connector_type = "google_ads"

    def test_connection(self) -> bool:
        creds = self.credentials or {}
        return bool(
            creds.get("customer_id")
            and creds.get("developer_token")
            and (creds.get("refresh_token") or creds.get("access_token"))
        )

    def fixture_data(self) -> Dict[str, Any]:
        return dict(DEMO_GOOGLE_ADS)

    def fetch_live_data(self) -> Dict[str, Any]:
        creds = self.credentials or {}
        try:
            from google.ads.googleads.client import GoogleAdsClient
        except ImportError as exc:
            raise RuntimeError("Install google-ads (opencore-cli[connectors])") from exc

        config = {
            "developer_token": creds.get("developer_token"),
            "refresh_token": creds.get("refresh_token"),
            "client_id": creds.get("client_id"),
            "client_secret": creds.get("client_secret"),
            "use_proto_plus": True,
        }
        if creds.get("login_customer_id"):
            config["login_customer_id"] = str(creds["login_customer_id"]).replace("-", "")

        client = GoogleAdsClient.load_from_dict(config)
        customer_id = str(creds["customer_id"]).replace("-", "")
        ga_service = client.get_service("GoogleAdsService")

        query = """
            SELECT
              campaign.name,
              metrics.impressions,
              metrics.clicks,
              metrics.conversions,
              metrics.cost_micros
            FROM campaign
            WHERE segments.date DURING LAST_30_DAYS
        """
        campaigns = []
        for row in ga_service.search(customer_id=customer_id, query=query):
            cost = row.metrics.cost_micros / 1_000_000
            campaigns.append(
                {
                    "name": row.campaign.name,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "conversions": row.metrics.conversions,
                    "cost": round(cost, 2),
                }
            )

        kw_query = """
            SELECT
              ad_group_criterion.keyword.text,
              metrics.cost_micros,
              metrics.conversions,
              ad_group_criterion.quality_info.quality_score
            FROM keyword_view
            WHERE segments.date DURING LAST_30_DAYS
        """
        keywords = []
        wasted = []
        for row in ga_service.search(customer_id=customer_id, query=kw_query):
            spend = row.metrics.cost_micros / 1_000_000
            conv = row.metrics.conversions
            kw = row.ad_group_criterion.keyword.text
            keywords.append(
                {
                    "keyword": kw,
                    "spend": round(spend, 2),
                    "conversions": conv,
                    "quality_score": row.ad_group_criterion.quality_info.quality_score,
                }
            )
            if spend > WASTE_SPEND_THRESHOLD and conv == 0:
                wasted.append({"keyword": kw, "spend": round(spend, 2), "conversions": 0, "days": 30})

        return {
            "campaigns": campaigns,
            "keywords": keywords,
            "wasted_keywords": wasted,
            "spend_aud": {"current": sum(c.get("cost", 0) for c in campaigns)},
        }
