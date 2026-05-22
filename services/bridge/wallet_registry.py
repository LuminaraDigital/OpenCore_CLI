"""Opt-in wallet registration for LDX migration."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from services.bridge.crypto_util import decrypt_text, encrypt_text
from services.bridge.models import Network, WalletRegistration

_BNB_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
_TON_RE = re.compile(r"^(EQ|UQ)[A-Za-z0-9_-]{46}$")


def validate_wallet_address(network: Network, address: str) -> bool:
    addr = (address or "").strip()
    if network == "bnb":
        return bool(_BNB_RE.match(addr))
    if network == "ton":
        return bool(_TON_RE.match(addr))
    return False


class WalletRegistry:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def register_wallet(
        self,
        entity_id: str,
        network: Literal["bnb", "ton"],
        wallet_address: str,
    ) -> WalletRegistration:
        if not validate_wallet_address(network, wallet_address):
            raise ValueError(f"Invalid {network} wallet address format")
        if self._db is None:
            raise RuntimeError("Database session required")
        from app.db.models import WalletRegistryRow

        enc = encrypt_text(wallet_address.strip())
        existing = (
            self._db.query(WalletRegistryRow)
            .filter(
                WalletRegistryRow.entity_id == entity_id,
                WalletRegistryRow.network == network,
            )
            .first()
        )
        now = datetime.now(timezone.utc)
        if existing:
            existing.wallet_encrypted = enc
            existing.updated_at = now
        else:
            self._db.add(
                WalletRegistryRow(
                    id=str(uuid.uuid4()),
                    entity_id=entity_id,
                    network=network,
                    wallet_encrypted=enc,
                    created_at=now,
                    updated_at=now,
                )
            )
        self._db.commit()
        return WalletRegistration(
            entity_id=entity_id,
            network=network,
            wallet_address=wallet_address.strip(),
            registered_at=now,
        )

    def get_wallet(self, entity_id: str, network: str) -> Optional[str]:
        from app.db.models import WalletRegistryRow

        row = (
            self._db.query(WalletRegistryRow)
            .filter(
                WalletRegistryRow.entity_id == entity_id,
                WalletRegistryRow.network == network,
            )
            .first()
        )
        if not row:
            return None
        return decrypt_text(row.wallet_encrypted)

    def list_registered(self, network: str) -> List[WalletRegistration]:
        from app.db.models import WalletRegistryRow

        rows = (
            self._db.query(WalletRegistryRow)
            .filter(WalletRegistryRow.network == network)
            .all()
        )
        out = []
        for r in rows:
            out.append(
                WalletRegistration(
                    entity_id=r.entity_id,
                    network=r.network,  # type: ignore[arg-type]
                    wallet_address=decrypt_text(r.wallet_encrypted),
                    registered_at=r.created_at,
                )
            )
        return out

    def get_unregistered(self, entity_ids: List[str], network: str = "bnb") -> List[str]:
        registered = {w.entity_id for w in self.list_registered(network)}
        return [e for e in entity_ids if e not in registered]

    def coverage_stats(self, entity_ids: List[str]) -> Dict[str, int]:
        bnb = {w.entity_id for w in self.list_registered("bnb")}
        ton = {w.entity_id for w in self.list_registered("ton")}
        either = bnb | ton
        return {
            "total_entities": len(entity_ids),
            "registered_bnb": len([e for e in entity_ids if e in bnb]),
            "registered_ton": len([e for e in entity_ids if e in ton]),
            "registered_any": len([e for e in entity_ids if e in either]),
            "unregistered": len([e for e in entity_ids if e not in either]),
        }
