"""Connector domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class SyncResult:
    success: bool
    connector_type: str
    profile_id: str
    rows_synced: int = 0
    error: Optional[str] = None
    synced_at: Optional[datetime] = None
    used_fixture: bool = False


@dataclass
class ConnectorStatus:
    connector_type: str
    auth_status: str
    last_sync: Optional[datetime] = None
    error: Optional[str] = None
    using_fixture: bool = False


@dataclass
class OAuthURL:
    auth_url: str
    state: str
    redirect_uri: str
    connector_type: str


@dataclass
class ParallelSyncReport:
    profile_id: str
    results: List[SyncResult] = field(default_factory=list)

    @property
    def all_success(self) -> bool:
        return all(r.success for r in self.results)
