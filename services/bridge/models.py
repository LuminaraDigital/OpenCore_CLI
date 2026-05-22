"""LDX bridge domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

EntityType = Literal["client", "agent"]
Network = Literal["bnb", "ton"]


@dataclass
class TokenAllocation:
    entity_id: str
    entity_type: EntityType
    luma_balance: int
    ldx_allocation: int
    profile_id_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "entity_type": self.entity_type,
            "luma_balance": self.luma_balance,
            "ldx_allocation": self.ldx_allocation,
            "profile_id_hash": self.profile_id_hash,
        }


@dataclass
class MigrationSnapshot:
    snapshot_id: str
    created_at: datetime
    cutoff_date: date
    total_entities: int
    total_ldx_to_mint: int
    allocation_breakdown: List[TokenAllocation]
    chain_verified: bool
    snapshot_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "created_at": self.created_at.isoformat(),
            "cutoff_date": self.cutoff_date.isoformat(),
            "total_entities": self.total_entities,
            "total_ldx_to_mint": self.total_ldx_to_mint,
            "allocation_breakdown": [a.to_dict() for a in self.allocation_breakdown],
            "chain_verified": self.chain_verified,
            "snapshot_hash": self.snapshot_hash,
        }


@dataclass
class WalletRegistration:
    entity_id: str
    network: Network
    wallet_address: str
    registered_at: datetime

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "network": self.network,
            "wallet_address": self.wallet_address,
            "registered_at": self.registered_at.isoformat(),
        }


@dataclass
class SimulationResult:
    total_transactions: int
    estimated_gas_bnb: float
    estimated_gas_usd: float
    addresses_without_wallet: int
    simulation_passed: bool
    warnings: List[str] = field(default_factory=list)
    mint_preview: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_transactions": self.total_transactions,
            "estimated_gas_bnb": self.estimated_gas_bnb,
            "estimated_gas_usd": self.estimated_gas_usd,
            "addresses_without_wallet": self.addresses_without_wallet,
            "simulation_passed": self.simulation_passed,
            "warnings": self.warnings,
            "mint_preview": self.mint_preview[:50],
        }
