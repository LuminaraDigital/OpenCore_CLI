"""Abstract marketing data connector."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional

from services.connectors.cache_store import last_sync_time, load_cache, save_cache
from services.connectors.credentials import load_credentials
from services.connectors.models import SyncResult


class BaseConnector(ABC):
    connector_type: str = "base"

    def __init__(self, profile_id: str, *, db_session=None) -> None:
        self.profile_id = profile_id
        self.db = db_session
        self._credentials: Optional[Dict[str, Any]] = None

    def connect(self, credentials: Dict[str, Any]) -> bool:
        from services.connectors.credentials import save_credentials

        save_credentials(self.profile_id, self.connector_type, credentials)
        self._credentials = credentials
        return self.test_connection()

    @property
    def credentials(self) -> Optional[Dict[str, Any]]:
        if self._credentials is None:
            self._credentials = load_credentials(self.profile_id, self.connector_type)
        return self._credentials

    @abstractmethod
    def test_connection(self) -> bool:
        ...

    def sync(self) -> SyncResult:
        try:
            if self.credentials and self.test_connection():
                data = self.fetch_live_data()
                used_fixture = False
            else:
                from services.luminara_honest import use_demo_fixtures

                if use_demo_fixtures():
                    data = self.fixture_data()
                    used_fixture = True
                else:
                    return SyncResult(
                        success=False,
                        connector_type=self.connector_type,
                        profile_id=self.profile_id,
                        error="Connector not connected — connect in Settings first.",
                    )
            save_cache(self.profile_id, self.connector_type, data, db_session=self.db)
            return SyncResult(
                success=True,
                connector_type=self.connector_type,
                profile_id=self.profile_id,
                rows_synced=len(data) if isinstance(data, dict) else 0,
                synced_at=datetime.utcnow(),
                used_fixture=used_fixture,
            )
        except Exception as exc:
            return SyncResult(
                success=False,
                connector_type=self.connector_type,
                profile_id=self.profile_id,
                error=str(exc),
            )

    @abstractmethod
    def fetch_live_data(self) -> Dict[str, Any]:
        ...

    @abstractmethod
    def fixture_data(self) -> Dict[str, Any]:
        ...

    def get_cached_data(
        self, metric_type: str = "full", days: int = 30
    ) -> Dict[str, Any]:
        data = load_cache(self.profile_id, self.connector_type, db_session=self.db)
        if not data:
            from services.luminara_honest import use_demo_fixtures

            if use_demo_fixtures():
                data = self.fixture_data()
            else:
                return {}
        if metric_type == "full":
            return data
        section = data.get(metric_type)
        return section if isinstance(section, dict) else {"value": section}

    def last_sync_time(self) -> Optional[datetime]:
        return last_sync_time(self.profile_id, self.connector_type, db_session=self.db)
