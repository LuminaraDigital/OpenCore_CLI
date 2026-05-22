"""Dry-run LDX airdrop simulation (no mainnet)."""

from __future__ import annotations

import logging
from typing import List, Optional

import httpx

from services.bridge.models import MigrationSnapshot, SimulationResult
from services.bridge.wallet_registry import WalletRegistry, validate_wallet_address

logger = logging.getLogger(__name__)

GAS_PER_TRANSFER_BNB = 0.000_065
BATCH_SIZE = 100
TXS_PER_BLOCK = 50
BLOCK_TIME_SEC = 3.0


def _fetch_bnb_usd() -> float:
    try:
        with httpx.Client(timeout=8.0) as client:
            r = client.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={"ids": "binancecoin", "vs_currencies": "usd"},
            )
            r.raise_for_status()
            return float(r.json()["binancecoin"]["usd"])
    except Exception as exc:
        logger.debug("CoinGecko BNB price unavailable: %s", exc)
        return 600.0


class TestnetSimulator:
    def __init__(self, db_session=None) -> None:
        self._db = db_session
        self._wallets = WalletRegistry(db_session)

    def simulate_airdrop(
        self,
        snapshot: MigrationSnapshot,
        preferred_network: str = "bnb",
    ) -> SimulationResult:
        warnings: List[str] = []
        mint_preview: List[dict] = []
        without_wallet = 0
        valid_tx = 0

        for alloc in snapshot.allocation_breakdown:
            if alloc.ldx_allocation <= 0:
                warnings.append(f"Skipping zero allocation for {alloc.entity_id}")
                continue

            wallet = self._wallets.get_wallet(alloc.entity_id, preferred_network)
            if not wallet:
                without_wallet += 1
                mint_preview.append(
                    {
                        "entity_id": alloc.entity_id,
                        "ldx": alloc.ldx_allocation,
                        "wallet": None,
                        "action": "manual_distribution_required",
                    }
                )
                continue

            if not validate_wallet_address(preferred_network, wallet):  # type: ignore[arg-type]
                warnings.append(f"Invalid wallet for {alloc.entity_id}")
                without_wallet += 1
                continue

            valid_tx += 1
            mint_preview.append(
                {
                    "entity_id": alloc.entity_id,
                    "ldx": alloc.ldx_allocation,
                    "wallet": wallet,
                    "action": f"Would mint {alloc.ldx_allocation} LDX to {wallet[:8]}…",
                }
            )

        batches = max(1, (valid_tx + BATCH_SIZE - 1) // BATCH_SIZE) if valid_tx else 0
        total_tx = valid_tx + batches  # batch overhead
        gas_bnb = total_tx * GAS_PER_TRANSFER_BNB
        bnb_usd = _fetch_bnb_usd()
        gas_usd = gas_bnb * bnb_usd

        blocks_needed = max(1, (total_tx + TXS_PER_BLOCK - 1) // TXS_PER_BLOCK) if total_tx else 0
        minutes = (blocks_needed * BLOCK_TIME_SEC) / 60.0
        if total_tx > 1000:
            warnings.append(
                f"Migration exceeds 1000 addresses — plan {batches} batch contract calls."
            )
        if without_wallet:
            warnings.append(
                f"{without_wallet} entities lack registered wallets — manual distribution required."
            )

        passed = valid_tx > 0 and without_wallet < len(snapshot.allocation_breakdown)
        return SimulationResult(
            total_transactions=total_tx,
            estimated_gas_bnb=round(gas_bnb, 6),
            estimated_gas_usd=round(gas_usd, 2),
            addresses_without_wallet=without_wallet,
            simulation_passed=passed,
            warnings=warnings,
            mint_preview=mint_preview,
        )
