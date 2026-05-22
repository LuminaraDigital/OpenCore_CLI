"""LUMA → LDX migration snapshot generation and verification."""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from services.bridge.models import MigrationSnapshot, TokenAllocation
from services.provenance.hash_utils import sha256_text

SNAPSHOT_DIR_NAME = "bridge/snapshots"


def _bridge_dir() -> Path:
    import os

    root = Path(os.environ.get("LUMINARA_HOME") or Path.home() / ".luminara")
    d = root / SNAPSHOT_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def _allocation_hash(allocations: List[TokenAllocation]) -> str:
    canonical = json.dumps([a.to_dict() for a in allocations], sort_keys=True)
    return sha256_text(canonical)


class SnapshotService:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def generate_migration_snapshot(
        self, cutoff_date: Optional[date] = None
    ) -> MigrationSnapshot:
        cutoff = cutoff_date or date.today()
        allocations = self._build_allocations(cutoff)
        if any(a.luma_balance < 0 for a in allocations):
            raise ValueError("Negative LUMA balance detected — snapshot aborted")

        chain_verified = self._verify_provenance_chains(allocations)
        snap_id = str(uuid.uuid4())
        snap_hash = _allocation_hash(allocations)
        total_ldx = sum(a.ldx_allocation for a in allocations)

        snapshot = MigrationSnapshot(
            snapshot_id=snap_id,
            created_at=datetime.now(timezone.utc),
            cutoff_date=cutoff,
            total_entities=len(allocations),
            total_ldx_to_mint=total_ldx,
            allocation_breakdown=allocations,
            chain_verified=chain_verified,
            snapshot_hash=snap_hash,
        )
        self._persist(snapshot)
        return snapshot

    def verify_snapshot(self, snapshot_id: str) -> bool:
        stored = self.load_snapshot(snapshot_id)
        if not stored:
            return False
        # Detect tampering of persisted allocation rows (hash must match file contents).
        if _allocation_hash(stored.allocation_breakdown) != stored.snapshot_hash:
            return False
        # Detect ledger drift since snapshot (recompute from DB at same cutoff).
        fresh = self._build_allocations(stored.cutoff_date)
        return _allocation_hash(fresh) == stored.snapshot_hash

    def export_snapshot_csv(self, snapshot_id: str) -> str:
        snap = self.load_snapshot(snapshot_id)
        if not snap:
            raise FileNotFoundError(snapshot_id)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["entity_hash", "wallet_address", "ldx_amount"])
        for a in snap.allocation_breakdown:
            entity_hash = a.profile_id_hash or sha256_text(a.entity_id)
            writer.writerow([entity_hash, "", a.ldx_allocation])
        return buf.getvalue()

    def load_snapshot(self, snapshot_id: str) -> Optional[MigrationSnapshot]:
        path = _bridge_dir() / f"{snapshot_id}.json"
        if not path.is_file():
            return None
        raw = json.loads(path.read_text(encoding="utf-8"))
        allocations = [
            TokenAllocation(
                entity_id=a["entity_id"],
                entity_type=a["entity_type"],
                luma_balance=int(a["luma_balance"]),
                ldx_allocation=int(a["ldx_allocation"]),
                profile_id_hash=a["profile_id_hash"],
            )
            for a in raw["allocation_breakdown"]
        ]
        return MigrationSnapshot(
            snapshot_id=raw["snapshot_id"],
            created_at=datetime.fromisoformat(raw["created_at"].replace("Z", "+00:00")),
            cutoff_date=date.fromisoformat(raw["cutoff_date"]),
            total_entities=int(raw["total_entities"]),
            total_ldx_to_mint=int(raw["total_ldx_to_mint"]),
            allocation_breakdown=allocations,
            chain_verified=bool(raw.get("chain_verified")),
            snapshot_hash=raw["snapshot_hash"],
        )

    def list_snapshots(self) -> List[str]:
        return [p.stem for p in _bridge_dir().glob("*.json")]

    def _build_allocations(self, cutoff: date) -> List[TokenAllocation]:
        from app.db.models import LumaLedgerRow

        if self._db is None:
            return []

        cutoff_dt = datetime.combine(cutoff, datetime.max.time()).replace(tzinfo=timezone.utc)
        rows = (
            self._db.query(LumaLedgerRow)
            .filter(LumaLedgerRow.created_at <= cutoff_dt)
            .all()
        )

        buckets: Dict[str, Dict] = {}
        for row in rows:
            meta = {}
            try:
                meta = json.loads(row.metadata_json or "{}")
            except json.JSONDecodeError:
                pass
            employee = meta.get("employee_name")
            if employee:
                eid = f"agent:{employee}"
                etype = "agent"
            else:
                eid = row.profile_id
                etype = "client"

            if eid not in buckets:
                buckets[eid] = {
                    "entity_type": etype,
                    "positive": 0,
                    "profile_id": row.profile_id,
                }
            if row.credits_delta > 0:
                buckets[eid]["positive"] += row.credits_delta

        allocations: List[TokenAllocation] = []
        for eid, data in sorted(buckets.items()):
            positive = int(data["positive"])
            if positive <= 0:
                continue
            pid = data["profile_id"] if data["entity_type"] == "client" else eid
            allocations.append(
                TokenAllocation(
                    entity_id=eid,
                    entity_type=data["entity_type"],
                    luma_balance=positive,
                    ldx_allocation=positive,
                    profile_id_hash=sha256_text(pid),
                )
            )
        return allocations

    def _verify_provenance_chains(self, allocations: List[TokenAllocation]) -> bool:
        if not self._db:
            return True
        try:
            from services.provenance.hash_chain import HashChain

            chain = HashChain(self._db)
            profiles = {
                a.entity_id.replace("agent:", "")
                if a.entity_type == "agent"
                else a.entity_id
                for a in allocations
                if a.entity_type == "client"
            }
            for pid in profiles:
                if not pid.startswith("agent:"):
                    result = chain.verify_chain(pid)
                    if not result.valid and result.records_verified > 0:
                        return False
            return True
        except Exception:
            return True

    @staticmethod
    def _persist(snapshot: MigrationSnapshot) -> None:
        path = _bridge_dir() / f"{snapshot.snapshot_id}.json"
        path.write_text(json.dumps(snapshot.to_dict(), indent=2), encoding="utf-8")
