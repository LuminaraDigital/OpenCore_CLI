"""Connector credentials — secrets in OS keychain, metadata on disk only."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from hermes_constants import get_hermes_home

from services.security.secret_store import CONNECTOR_TO_SECRET_KEY, SecretStore

logger = logging.getLogger(__name__)

# Never written to JSON files — only to OS keychain via SecretStore.
_SECRET_FIELDS = frozenset(
    {
        "access_token",
        "refresh_token",
        "api_key",
        "client_secret",
        "developer_token",
        "smtp_password",
        "token",
    }
)

_store = SecretStore()


def _cred_dir(profile_id: str) -> Path:
    return get_hermes_home() / "connectors" / "credentials" / profile_id


def _normalize_connector(connector_type: str) -> str:
    return connector_type.replace("search_console", "gsc")


def _secret_key(connector_type: str) -> Optional[str]:
    return CONNECTOR_TO_SECRET_KEY.get(_normalize_connector(connector_type))


def _extract_secrets(credentials: Dict[str, Any]) -> Dict[str, str]:
    """Pull secret fields into a blob for keychain storage."""
    blob: Dict[str, str] = {}
    for field in _SECRET_FIELDS:
        val = credentials.get(field)
        if val is not None and str(val).strip():
            blob[field] = str(val)
    return blob


def save_credentials(profile_id: str, connector_type: str, credentials: Dict[str, Any]) -> None:
    key = _normalize_connector(connector_type)
    path = _cred_dir(profile_id)
    path.mkdir(parents=True, exist_ok=True)

    creds = dict(credentials)
    secret_blob = _extract_secrets(creds)
    for field in _SECRET_FIELDS:
        creds.pop(field, None)

    sk = _secret_key(key)
    if secret_blob and sk:
        _store.store_secret(profile_id, sk, json.dumps(secret_blob, ensure_ascii=False))

    (path / f"{key}.json").write_text(json.dumps(creds, indent=2), encoding="utf-8")


def load_credentials(profile_id: str, connector_type: str) -> Optional[Dict[str, Any]]:
    key = _normalize_connector(connector_type)
    path = _cred_dir(profile_id) / f"{key}.json"
    meta: Dict[str, Any] = {}
    if path.is_file():
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            meta = {}

    sk = _secret_key(key)
    if sk:
        raw = _store.get_secret(profile_id, sk)
        if raw:
            try:
                secrets = json.loads(raw)
                if isinstance(secrets, dict):
                    meta = {**meta, **secrets}
            except json.JSONDecodeError:
                meta["access_token"] = raw

    if not meta:
        return None
    return meta


def list_registered(profile_id: str) -> list[str]:
    path = _cred_dir(profile_id)
    names: set[str] = set()
    if path.is_dir():
        names.update(p.stem for p in path.glob("*.json"))
    for sk in _store.list_secret_keys(profile_id):
        for conn, key in CONNECTOR_TO_SECRET_KEY.items():
            if key == sk and conn != "search_console":
                names.add(conn)
    return sorted(names)


def delete_credentials(profile_id: str, connector_type: str) -> None:
    key = _normalize_connector(connector_type)
    path = _cred_dir(profile_id) / f"{key}.json"
    if path.is_file():
        path.unlink()
    sk = _secret_key(key)
    if sk:
        _store.delete_secret(profile_id, sk)
