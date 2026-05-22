"""OS keychain secret store tests (mocked keyring backend)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from services.security.secret_store import KNOWN_SECRET_KEYS, SecretStore


@pytest.fixture
def mock_keyring():
    storage: dict[tuple[str, str], str] = {}

    def set_password(service: str, key: str, value: str) -> None:
        storage[(service, key)] = value

    def get_password(service: str, key: str) -> str | None:
        return storage.get((service, key))

    def delete_password(service: str, key: str) -> None:
        storage.pop((service, key), None)

    kr = MagicMock()
    kr.set_password = set_password
    kr.get_password = get_password
    kr.delete_password = delete_password
    kr.errors = MagicMock()
    kr.errors.PasswordDeleteError = KeyError

    with patch.dict("sys.modules", {"keyring": kr}):
        yield storage, kr


def test_store_and_get_secret(mock_keyring):
    storage, _kr = mock_keyring
    store = SecretStore()
    store.store_secret("acme", "ga4_token", "secret-token-value")
    assert store.get_secret("acme", "ga4_token") == "secret-token-value"
    assert ("luminara-acme", "ga4_token") in storage


def test_delete_secret(mock_keyring):
    store = SecretStore()
    store.store_secret("p1", "email_api_key", "mc-key-123")
    store.delete_secret("p1", "email_api_key")
    assert store.get_secret("p1", "email_api_key") is None


def test_list_secret_keys_returns_names_only(mock_keyring):
    store = SecretStore()
    store.store_secret("p1", "ga4_token", "a")
    store.store_secret("p1", "gsc_token", "b")
    keys = store.list_secret_keys("p1")
    assert "ga4_token" in keys
    assert "gsc_token" in keys
    assert "google_ads_token" not in keys
    assert all(k in KNOWN_SECRET_KEYS for k in keys)
    assert "a" not in keys and "b" not in keys


def test_refuses_empty_secret(mock_keyring):
    store = SecretStore()
    with pytest.raises(ValueError, match="empty"):
        store.store_secret("p1", "smtp_password", "")


def test_credentials_use_keychain_not_plaintext_file(tmp_path, monkeypatch, mock_keyring):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / ".luminara"))
    from services.connectors import credentials

    credentials.save_credentials(
        "client1",
        "ga4",
        {
            "property_id": "123",
            "access_token": "tok_live",
            "refresh_token": "ref_live",
        },
    )
    path = tmp_path / ".luminara" / "connectors" / "credentials" / "client1" / "ga4.json"
    assert path.is_file()
    on_disk = path.read_text(encoding="utf-8")
    assert "tok_live" not in on_disk
    assert "ref_live" not in on_disk
    assert "property_id" in on_disk

    loaded = credentials.load_credentials("client1", "ga4")
    assert loaded is not None
    assert loaded.get("access_token") == "tok_live"
    assert loaded.get("property_id") == "123"
