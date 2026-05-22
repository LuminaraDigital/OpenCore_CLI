"""Orchestrates marketing connector registration, OAuth, and parallel sync."""

from __future__ import annotations

import json
import logging
import os
import secrets
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

import httpx

from hermes_constants import get_hermes_home

from services.connectors.base_connector import BaseConnector
from services.connectors.credentials import (
    delete_credentials,
    list_registered,
    load_credentials,
    save_credentials,
)
from services.connectors.email_connector import EmailConnector
from services.connectors.gmail_connector import GmailConnector, GMAIL_SCOPE
from services.connectors.ga4_connector import GA4Connector, GA4_SCOPE
from services.connectors.google_ads_connector import GoogleAdsConnector, ADS_SCOPE
from services.connectors.models import ConnectorStatus, OAuthURL, ParallelSyncReport, SyncResult
from services.connectors.oauth_redirect import get_oauth_redirect_uri
from services.connectors.search_console_connector import SearchConsoleConnector, GSC_SCOPE

logger = logging.getLogger(__name__)

CONNECTOR_TYPES = ("ga4", "google_ads", "gsc", "gmail", "email")

OAUTH_SCOPES: Dict[str, str] = {
    "ga4": GA4_SCOPE,
    "google_ads": ADS_SCOPE,
    "gsc": GSC_SCOPE,
    "search_console": GSC_SCOPE,
    "gmail": GMAIL_SCOPE,
}

_CONNECTOR_CLASSES: Dict[str, Type[BaseConnector]] = {
    "ga4": GA4Connector,
    "google_ads": GoogleAdsConnector,
    "gsc": SearchConsoleConnector,
    "search_console": SearchConsoleConnector,
    "email": EmailConnector,
    "gmail": GmailConnector,
}


def _normalize_type(connector_type: str) -> str:
    return "gsc" if connector_type == "search_console" else connector_type


def _oauth_pending_dir() -> Path:
    return get_hermes_home() / "connectors" / "oauth_pending"


class ConnectorManager:
    def __init__(self, *, db_session=None) -> None:
        self.db = db_session

    def _connector(self, profile_id: str, connector_type: str) -> BaseConnector:
        key = _normalize_type(connector_type)
        cls = _CONNECTOR_CLASSES.get(key)
        if not cls:
            raise ValueError(f"Unknown connector type: {connector_type}")
        return cls(profile_id, db_session=self.db)

    def register_connector(
        self,
        profile_id: str,
        connector_type: str,
        credentials: Dict[str, Any],
    ) -> bool:
        key = _normalize_type(connector_type)
        connector = self._connector(profile_id, key)
        return connector.connect(credentials)

    def sync_all(self, profile_id: str) -> ParallelSyncReport:
        registered = set(list_registered(profile_id))
        targets = list(CONNECTOR_TYPES) if not registered else [
            t for t in CONNECTOR_TYPES if t in registered
        ]
        if not targets:
            targets = list(CONNECTOR_TYPES)

        results: List[SyncResult] = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {
                pool.submit(self._connector(profile_id, t).sync): t for t in targets
            }
            for fut in as_completed(futures):
                try:
                    results.append(fut.result())
                except Exception as exc:
                    ctype = futures[fut]
                    results.append(
                        SyncResult(
                            success=False,
                            connector_type=ctype,
                            profile_id=profile_id,
                            error=str(exc),
                        )
                    )
        return ParallelSyncReport(profile_id=profile_id, results=results)

    def get_connector_status(self, profile_id: str) -> List[ConnectorStatus]:
        statuses: List[ConnectorStatus] = []
        for ctype in CONNECTOR_TYPES:
            creds = load_credentials(profile_id, ctype)
            connector = self._connector(profile_id, ctype)
            last = connector.last_sync_time()
            auth = "disconnected"
            using_fixture = True
            if ctype == "gmail":
                try:
                    from services.lead_gen.gmail_imap import (
                        apply_gmail_app_password_env,
                        gmail_app_password_configured,
                    )

                    apply_gmail_app_password_env()
                    if gmail_app_password_configured():
                        auth = "connected"
                        using_fixture = False
                        statuses.append(
                            ConnectorStatus(
                                connector_type=ctype,
                                auth_status=auth,
                                last_sync=last,
                                using_fixture=using_fixture,
                            )
                        )
                        continue
                except Exception:
                    pass
            if creds:
                has_oauth = bool(
                    creds.get("refresh_token") or creds.get("access_token")
                )
                has_api_key = bool(creds.get("api_key"))
                if has_oauth or has_api_key or connector.test_connection():
                    auth = "connected"
                    using_fixture = False
                else:
                    auth = "demo"
            statuses.append(
                ConnectorStatus(
                    connector_type=ctype,
                    auth_status=auth,
                    last_sync=last,
                    using_fixture=using_fixture or not creds,
                )
            )
        return statuses

    def initiate_oauth(
        self,
        connector_type: str,
        *,
        profile_id: str,
        redirect_uri: Optional[str] = None,
    ) -> OAuthURL:
        key = _normalize_type(connector_type)
        if key == "email":
            raise ValueError("Email connectors use API keys, not OAuth")

        try:
            from app.env_loader import load_home_env

            load_home_env(override=True)
        except Exception:
            pass

        client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
        client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
        if not client_id or not client_secret or client_id == "CONFIGURE_GOOGLE_OAUTH_CLIENT_ID":
            raise ValueError(
                "Google OAuth is not configured. In Luminara: Settings → Google account → "
                "Import OAuth client JSON, then click Restart backend."
            )

        redirect = redirect_uri or get_oauth_redirect_uri()
        state = secrets.token_urlsafe(24)
        pending = {
            "profile_id": profile_id,
            "connector_type": key,
            "redirect_uri": redirect,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        _oauth_pending_dir().mkdir(parents=True, exist_ok=True)
        (_oauth_pending_dir() / f"{state}.json").write_text(
            json.dumps(pending), encoding="utf-8"
        )

        scope = OAUTH_SCOPES[key]
        params = {
            "client_id": client_id,
            "redirect_uri": redirect,
            "response_type": "code",
            "scope": scope,
            "access_type": "offline",
            "prompt": "consent",
            "state": f"{profile_id}:{key}:{state}",
        }
        auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(
            params
        )
        return OAuthURL(
            auth_url=auth_url,
            state=params["state"],
            redirect_uri=redirect,
            connector_type=key,
        )

    def handle_oauth_callback(self, connector_type: str, code: str, state: str) -> bool:
        try:
            from app.env_loader import load_home_env

            load_home_env(override=True)
        except Exception:
            pass

        profile_id, key, nonce = self._parse_state(state, connector_type)
        pending_path = _oauth_pending_dir() / f"{nonce}.json"
        if not pending_path.is_file():
            raise ValueError(
                "OAuth session expired or was started in another app instance. "
                "Click Connect again and finish sign-in without closing the window."
            )

        pending = json.loads(pending_path.read_text(encoding="utf-8"))
        pending_path.unlink(missing_ok=True)

        redirect = pending.get("redirect_uri") or get_oauth_redirect_uri()
        tokens = self._exchange_code(code, redirect)
        creds = {
            **tokens,
            "client_id": os.environ.get("GOOGLE_OAUTH_CLIENT_ID"),
            "client_secret": os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET"),
        }
        creds.update(self._enrich_after_oauth(profile_id, key, creds))
        save_credentials(profile_id, key, creds)
        return self._oauth_authorized(profile_id, key)

    @staticmethod
    def _oauth_authorized(profile_id: str, key: str) -> bool:
        creds = load_credentials(profile_id, key) or {}
        return bool(creds.get("refresh_token") or creds.get("access_token"))

    def _enrich_after_oauth(
        self, profile_id: str, key: str, creds: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Attach property/site/customer hints after token exchange."""
        extra: Dict[str, Any] = {}
        if key == "ga4":
            pid = _discover_ga4_property_id(creds)
            if pid:
                extra["property_id"] = pid
        elif key == "gsc":
            site = _discover_gsc_site(creds)
            if site:
                extra["site_url"] = site
        elif key == "google_ads":
            dev = os.environ.get("GOOGLE_ADS_DEVELOPER_TOKEN", "").strip()
            if dev:
                extra["developer_token"] = dev
            cid = os.environ.get("GOOGLE_ADS_CUSTOMER_ID", "").strip()
            if cid:
                extra["customer_id"] = cid.replace("-", "")
            login = os.environ.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "").strip()
            if login:
                extra["login_customer_id"] = login.replace("-", "")
        return extra

    def revoke_connector(self, profile_id: str, connector_type: str) -> None:
        key = _normalize_type(connector_type)
        delete_credentials(profile_id, key)

    @staticmethod
    def _parse_state(state: str, connector_type: str) -> tuple[str, str, str]:
        parts = state.split(":")
        if len(parts) >= 3:
            return parts[0], parts[1], parts[2]
        key = _normalize_type(connector_type)
        return "default", key, state

    @staticmethod
    def _exchange_code(code: str, redirect_uri: str) -> Dict[str, Any]:
        client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
        client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
        if not client_id or not client_secret:
            raise ValueError(
                "GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET required"
            )
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                    "grant_type": "authorization_code",
                },
            )
            try:
                resp.raise_for_status()
            except httpx.HTTPStatusError as exc:
                body = exc.response.text[:500]
                raise ValueError(
                    f"Google token exchange failed ({exc.response.status_code}): {body}. "
                    "Ensure redirect URI http://localhost is added in Google Cloud Console."
                ) from exc
            return resp.json()


def _discover_ga4_property_id(creds: Dict[str, Any]) -> Optional[str]:
    try:
        from google.analytics.admin_v1beta import AnalyticsAdminServiceClient
        from google.oauth2.credentials import Credentials

        oauth = Credentials(
            token=creds.get("access_token"),
            refresh_token=creds.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=creds.get("client_id"),
            client_secret=creds.get("client_secret"),
        )
        client = AnalyticsAdminServiceClient(credentials=oauth)
        for account in client.list_account_summaries():
            props = getattr(account, "property_summaries", None) or []
            for prop in props:
                raw = getattr(prop, "property", "") or ""
                if raw.startswith("properties/"):
                    return raw.split("/", 1)[1]
    except Exception as exc:
        logger.debug("GA4 property discovery skipped: %s", exc)
    return None


def _discover_gsc_site(creds: Dict[str, Any]) -> Optional[str]:
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        oauth = Credentials(
            token=creds.get("access_token"),
            refresh_token=creds.get("refresh_token"),
            token_uri="https://oauth2.googleapis.com/token",
            client_id=creds.get("client_id"),
            client_secret=creds.get("client_secret"),
        )
        service = build("searchconsole", "v1", credentials=oauth, cache_discovery=False)
        resp = service.sites().list().execute()
        for entry in resp.get("siteEntry", []):
            url = entry.get("siteUrl")
            if url and entry.get("permissionLevel") in (
                "siteOwner",
                "siteFullUser",
                "siteRestrictedUser",
            ):
                return url
    except Exception as exc:
        logger.debug("GSC site discovery skipped: %s", exc)
    return None
