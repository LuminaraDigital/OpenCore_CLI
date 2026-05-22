"""SHA-256 helpers for provenance chain."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


GENESIS_SEED = "LUMINARA_GENESIS_V1"
GENESIS_HASH = hashlib.sha256(GENESIS_SEED.encode("utf-8")).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def payload_digest(payload: Dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256_text(canonical)


def compute_record_hash(
    previous_hash: str,
    record_type: str,
    payload_hash: str,
    created_at_iso: str,
) -> str:
    material = f"{previous_hash}|{record_type}|{payload_hash}|{created_at_iso}"
    return sha256_text(material)
