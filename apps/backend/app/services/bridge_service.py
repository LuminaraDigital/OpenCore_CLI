"""LDX bridge orchestration for FastAPI."""

from __future__ import annotations

import os
from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.db.models import ClientAccount, LumaBalance, LumaLedgerRow
from services.bridge.ldx_token_spec import LDXTokenSpec
from services.bridge.snapshot_service import SnapshotService
from services.bridge.testnet_simulator import TestnetSimulator
from services.bridge.wallet_registry import WalletRegistry
from services.provenance.hash_chain import HashChain


MIGRATION_CLIENT_TARGET = 200
MIGRATION_INDUSTRY_TARGET = 5


class BridgeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.snapshots = SnapshotService(db)
        self.wallets = WalletRegistry(db)
        self.simulator = TestnetSimulator(db)

    def generate_snapshot(self, cutoff_date: Optional[date] = None) -> Dict[str, Any]:
        snap = self.snapshots.generate_migration_snapshot(cutoff_date=cutoff_date)
        return snap.to_dict()

    def get_snapshot(self, snapshot_id: str) -> Optional[Dict[str, Any]]:
        snap = self.snapshots.load_snapshot(snapshot_id)
        return snap.to_dict() if snap else None

    def verify_snapshot(self, snapshot_id: str) -> Dict[str, Any]:
        ok = self.snapshots.verify_snapshot(snapshot_id)
        return {"snapshot_id": snapshot_id, "verified": ok}

    def export_csv(self, snapshot_id: str) -> str:
        return self.snapshots.export_snapshot_csv(snapshot_id)

    def run_simulation(self, snapshot_id: str) -> Dict[str, Any]:
        snap = self.snapshots.load_snapshot(snapshot_id)
        if not snap:
            raise FileNotFoundError(snapshot_id)
        return self.simulator.simulate_airdrop(snap).to_dict()

    def register_wallet(
        self, entity_id: str, network: str, wallet_address: str
    ) -> Dict[str, Any]:
        reg = self.wallets.register_wallet(entity_id, network, wallet_address)  # type: ignore[arg-type]
        return reg.to_dict()

    def wallet_status(self) -> Dict[str, Any]:
        entity_ids = self._allocation_entity_ids()
        stats = self.wallets.coverage_stats(entity_ids)
        unregistered = self.wallets.get_unregistered(entity_ids)
        return {
            **stats,
            "unregistered_entity_ids": [
                self._anonymise_entity(e) for e in unregistered[:100]
            ],
        }

    def readiness(self) -> Dict[str, Any]:
        active_clients = (
            self.db.query(ClientAccount).count()
            if self.db.query(ClientAccount).first()
            else self._clients_with_balance()
        )
        industries = self._exchange_industry_count()
        chain_ok = self._global_chain_ok()
        snapshots = self.snapshots.list_snapshots()
        all_verified = all(self.snapshots.verify_snapshot(sid) for sid in snapshots) if snapshots else False

        checklist = {
            "active_clients_200": {
                "met": active_clients >= MIGRATION_CLIENT_TARGET,
                "current": active_clients,
                "target": MIGRATION_CLIENT_TARGET,
            },
            "benchmark_exchange_industries": {
                "met": industries >= MIGRATION_INDUSTRY_TARGET,
                "current": industries,
                "target": MIGRATION_INDUSTRY_TARGET,
            },
            "provenance_chain_verified": {"met": chain_ok, "current": chain_ok, "target": True},
            "snapshot_hashes_verified": {
                "met": all_verified,
                "current": len([s for s in snapshots if self.snapshots.verify_snapshot(s)]),
                "target": len(snapshots),
            },
            "legal_review_complete": {
                "met": os.environ.get("LDX_LEGAL_REVIEW") == "1",
                "current": False,
                "target": True,
                "placeholder": True,
            },
            "smart_contract_audited": {
                "met": os.environ.get("LDX_CONTRACT_AUDIT") == "1",
                "current": False,
                "target": True,
                "placeholder": True,
            },
        }
        ready = all(item["met"] for item in checklist.values())
        return {
            "ready_for_migration": ready,
            "checklist": checklist,
            "milestones": self._client_milestones(active_clients, industries),
        }

    def token_spec(self) -> Dict[str, Any]:
        spec = LDXTokenSpec.load()
        return {
            "spec": spec.to_dict(),
            "markdown": spec.generate_contract_spec_doc(),
        }

    def profile_allocation(self, profile_id: str) -> Dict[str, Any]:
        bal = (
            self.db.query(LumaBalance)
            .filter(LumaBalance.profile_id == profile_id)
            .first()
        )
        balance = int(bal.balance) if bal and bal.balance > 0 else 0
        bnb = self.wallets.get_wallet(profile_id, "bnb")
        ton = self.wallets.get_wallet(profile_id, "ton")
        return {
            "profile_id": profile_id,
            "luma_balance": balance,
            "ldx_allocation": balance,
            "wallet_bnb": bnb,
            "wallet_ton": ton,
        }

    def _clients_with_balance(self) -> int:
        return (
            self.db.query(LumaBalance)
            .filter(LumaBalance.balance > 0)
            .count()
        )

    def _allocation_entity_ids(self) -> List[str]:
        snap = self.snapshots._build_allocations(date.today())  # noqa: SLF001
        return [a.entity_id for a in snap]

    def _exchange_industry_count(self) -> int:
        from app.services.exchange_service import ExchangeService

        cov = ExchangeService(self.db).coverage()
        return len(cov.get("by_industry") or {})

    def _global_chain_ok(self) -> bool:
        profiles = (
            self.db.query(LumaLedgerRow.profile_id).distinct().limit(20).all()
        )
        chain = HashChain(self.db)
        for (pid,) in profiles:
            v = chain.verify_chain(pid)
            if not v.valid and v.records_verified > 0:
                return False
        return True

    @staticmethod
    def _anonymise_entity(entity_id: str) -> str:
        if entity_id.startswith("agent:"):
            return f"agent-…{entity_id[-4:]}"
        return f"client-…{entity_id[-6:]}"

    @staticmethod
    def _client_milestones(active_clients: int, industries: int) -> List[Dict[str, Any]]:
        return [
            {
                "id": 1,
                "label": "LUMA Credits launched",
                "complete": True,
                "progress": None,
            },
            {
                "id": 2,
                "label": "200 active clients with balances",
                "complete": active_clients >= MIGRATION_CLIENT_TARGET,
                "progress": {"current": active_clients, "target": MIGRATION_CLIENT_TARGET},
            },
            {
                "id": 3,
                "label": "Benchmark exchange live (5+ industries)",
                "complete": industries >= MIGRATION_INDUSTRY_TARGET,
                "progress": {"current": industries, "target": MIGRATION_INDUSTRY_TARGET},
            },
            {
                "id": 4,
                "label": "LDX Token launch — your credits convert",
                "complete": False,
                "progress": None,
            },
        ]
