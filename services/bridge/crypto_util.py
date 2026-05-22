"""Encrypt wallet addresses at rest (key from Luminara JWT secret)."""

from __future__ import annotations

import base64
import hashlib

from services.auth.keychain_secret import get_jwt_secret


def _fernet():
    try:
        from cryptography.fernet import Fernet
    except ImportError as exc:
        raise RuntimeError("cryptography package required for wallet registry") from exc
    digest = hashlib.sha256(get_jwt_secret().encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_text(plain: str) -> str:
    return _fernet().encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_text(token: str) -> str:
    return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
