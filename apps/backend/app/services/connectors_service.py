"""Marketing connector OAuth and sync."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.db import repositories as repo
from services.connectors.connector_manager import ConnectorManager

CONNECTORS = ("ga4", "google_ads", "gsc", "gmail", "email")


class ConnectorsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.manager = ConnectorManager(db_session=db)

    def status(self, profile_id: str) -> List[Dict[str, Any]]:
        rows = {r.connector_name: r for r in repo.list_connectors(self.db, profile_id)}
        statuses = {s.connector_type: s for s in self.manager.get_connector_status(profile_id)}
        out = []
        for name in CONNECTORS:
            row = rows.get(name)
            live = statuses.get(name)
            auth = live.auth_status if live else (row.auth_status if row else "disconnected")
            last = live.last_sync if live and live.last_sync else (
                row.last_sync if row else None
            )
            out.append(
                {
                    "connector": name,
                    "auth_status": auth,
                    "last_sync": last.isoformat() if last else None,
                    "using_fixture": live.using_fixture if live else False,
                    "config": row.config_json if row else "{}",
                }
            )
        return out

    def initiate_oauth(
        self, connector: str, profile_id: str, redirect_uri: Optional[str] = None
    ) -> Dict[str, Any]:
        oauth = self.manager.initiate_oauth(
            connector, profile_id=profile_id, redirect_uri=redirect_uri
        )
        repo.upsert_connector(
            self.db,
            profile_id=profile_id,
            connector_name=_normalize(connector),
            auth_status="pending",
            config={"redirect_uri": oauth.redirect_uri, "auth_url": oauth.auth_url},
        )
        return {
            "connector": oauth.connector_type,
            "auth_url": oauth.auth_url,
            "state": oauth.state,
            "redirect_uri": oauth.redirect_uri,
            "message": "Complete OAuth in the desktop window or system browser",
        }

    def handle_oauth_callback(
        self, connector: str, code: str, state: str, profile_id: Optional[str] = None
    ) -> Dict[str, Any]:
        if profile_id is None and ":" in state:
            profile_id = state.split(":")[0]
        key = _normalize(connector)
        try:
            ok = self.manager.handle_oauth_callback(connector, code, state)
        except Exception as exc:
            if profile_id:
                repo.upsert_connector(
                    self.db,
                    profile_id=profile_id,
                    connector_name=key,
                    auth_status="error",
                )
            return {
                "success": False,
                "connector": key,
                "profile_id": profile_id,
                "error": str(exc),
            }
        if profile_id:
            repo.upsert_connector(
                self.db,
                profile_id=profile_id,
                connector_name=key,
                auth_status="connected" if ok else "error",
                last_sync=datetime.now(timezone.utc) if ok else None,
            )
        return {"success": ok, "connector": key, "profile_id": profile_id}

    def connect_email(
        self,
        profile_id: str,
        platform: str,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        creds: Dict[str, Any] = {"platform": platform}
        if api_key:
            creds["api_key"] = api_key
        if api_url:
            creds["api_url"] = api_url
        ok = self.manager.register_connector(profile_id, "email", creds)
        status = "connected" if ok else "pending"
        repo.upsert_connector(
            self.db,
            profile_id=profile_id,
            connector_name="email",
            auth_status=status,
            config={"platform": platform, "has_api_key": bool(api_key)},
        )
        return {"connector": "email", "auth_status": status, "platform": platform}

    def sync_all(self, profile_id: Optional[str] = None) -> Dict[str, Any]:
        from services import business_dna_service as dna_svc

        if not profile_id:
            profiles = dna_svc.list_profiles()
            profile_id = profiles[0].profile_id if profiles else "default"

        report = self.manager.sync_all(profile_id)
        now = datetime.now(timezone.utc)
        synced = []
        for result in report.results:
            if result.success:
                repo.upsert_connector(
                    self.db,
                    profile_id=profile_id,
                    connector_name=result.connector_type,
                    auth_status="demo" if result.used_fixture else "connected",
                    last_sync=result.synced_at or now,
                )
                synced.append(result.connector_type)
        return {
            "profile_id": profile_id,
            "synced": synced,
            "at": now.isoformat(),
            "results": [
                {
                    "connector": r.connector_type,
                    "success": r.success,
                    "used_fixture": r.used_fixture,
                    "error": r.error,
                }
                for r in report.results
            ],
        }

    def last_sync(self, profile_id: str) -> Dict[str, Any]:
        statuses = self.manager.get_connector_status(profile_id)
        return {
            s.connector_type: s.last_sync.isoformat() if s.last_sync else None
            for s in statuses
        }

    def revoke(self, profile_id: str, connector: str) -> Dict[str, Any]:
        self.manager.revoke_connector(profile_id, connector)
        repo.upsert_connector(
            self.db,
            profile_id=profile_id,
            connector_name=_normalize(connector),
            auth_status="disconnected",
            last_sync=None,
        )
        return {"revoked": _normalize(connector), "profile_id": profile_id}


def _normalize(connector: str) -> str:
    return "gsc" if connector == "search_console" else connector
