"""OS keychain-backed secret storage (never SQLite, YAML, or logs)."""

from __future__ import annotations

import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

# Canonical secret key names for Luminara Desktop connectors.
KNOWN_SECRET_KEYS = frozenset(
    {
        "ga4_token",
        "google_ads_token",
        "gsc_token",
        "gmail_token",
        "email_api_key",
        "smtp_password",
    }
)

CONNECTOR_TO_SECRET_KEY = {
    "ga4": "ga4_token",
    "google_ads": "google_ads_token",
    "gsc": "gsc_token",
    "search_console": "gsc_token",
    "gmail": "gmail_token",
    "email": "email_api_key",
}


def _service_name(profile_id: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in profile_id)
    return f"luminara-{safe}"


class SecretStore:
    """Cross-platform secret storage via the ``keyring`` library."""

    def store_secret(self, profile_id: str, key_name: str, value: str) -> None:
        if not value:
            raise ValueError("Refusing to store empty secret")
        try:
            import keyring
        except ImportError as exc:
            raise RuntimeError(
                "keyring is required for secret storage (pip install keyring)"
            ) from exc
        service = _service_name(profile_id)
        keyring.set_password(service, key_name, value)
        logger.debug("Stored secret %s for profile %s in OS keychain", key_name, profile_id)

    def get_secret(self, profile_id: str, key_name: str) -> Optional[str]:
        try:
            import keyring
        except ImportError:
            return None
        service = _service_name(profile_id)
        try:
            return keyring.get_password(service, key_name)
        except Exception as exc:
            logger.warning("Keychain read failed for %s: %s", key_name, exc)
            return None

    def delete_secret(self, profile_id: str, key_name: str) -> None:
        try:
            import keyring
        except ImportError:
            return
        service = _service_name(profile_id)
        try:
            keyring.delete_password(service, key_name)
        except keyring.errors.PasswordDeleteError:
            pass
        except Exception as exc:
            logger.warning("Keychain delete failed for %s: %s", key_name, exc)

    def list_secret_keys(self, profile_id: str) -> List[str]:
        """Return key names that have values in the keychain (not the values)."""
        found: List[str] = []
        for key_name in sorted(KNOWN_SECRET_KEYS):
            if self.get_secret(profile_id, key_name):
                found.append(key_name)
        return found
