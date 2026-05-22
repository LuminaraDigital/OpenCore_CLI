"""Per-profile SHA-256 hash chain for tamper-evident provenance."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from services.provenance.hash_utils import (
    GENESIS_HASH,
    compute_record_hash,
    payload_digest,
    sha256_text,
)
from services.provenance.models import (
    ChainVerificationResult,
    ProvenanceRecord,
    TaskProvenanceProof,
)

logger = logging.getLogger(__name__)


def _row_to_record(row) -> ProvenanceRecord:
    payload = json.loads(row.payload) if isinstance(row.payload, str) else row.payload
    return ProvenanceRecord(
        record_id=row.id,
        entity_id=row.entity_id,
        chain_position=row.chain_position,
        record_type=row.record_type,
        payload_hash=row.payload_hash,
        payload=payload,
        previous_hash=row.previous_hash,
        record_hash=row.record_hash,
        created_at=row.created_at,
    )


class HashChain:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def append(self, record_type: str, payload: dict, entity_id: str) -> ProvenanceRecord:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        latest = (
            db.query(ProvenanceChainRow)
            .filter(ProvenanceChainRow.entity_id == entity_id)
            .order_by(ProvenanceChainRow.chain_position.desc())
            .first()
        )
        previous_hash = latest.record_hash if latest else GENESIS_HASH
        position = (latest.chain_position + 1) if latest else 0
        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        p_hash = payload_digest(payload)
        r_hash = compute_record_hash(previous_hash, record_type, p_hash, created_at)
        record_id = str(uuid.uuid4())

        row = ProvenanceChainRow(
            id=record_id,
            entity_id=entity_id,
            chain_position=position,
            record_type=record_type,
            payload_hash=p_hash,
            payload=json.dumps(payload, sort_keys=True),
            previous_hash=previous_hash,
            record_hash=r_hash,
            created_at=created_at,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return _row_to_record(row)

    def verify_chain(self, entity_id: str) -> ChainVerificationResult:
        records = self._load_all(entity_id)
        if not records:
            return ChainVerificationResult(
                valid=True,
                records_verified=0,
                message="Empty chain (no records yet).",
            )

        expected_prev = GENESIS_HASH
        for rec in records:
            if rec.previous_hash != expected_prev:
                return ChainVerificationResult(
                    valid=False,
                    records_verified=rec.chain_position,
                    first_tampered_position=rec.chain_position,
                    message=(
                        f"Broken link at position {rec.chain_position}: "
                        f"previous_hash does not match prior record."
                    ),
                )
            recalc = compute_record_hash(
                rec.previous_hash,
                rec.record_type,
                rec.payload_hash,
                rec.created_at,
            )
            if recalc != rec.record_hash:
                return ChainVerificationResult(
                    valid=False,
                    records_verified=rec.chain_position,
                    first_tampered_position=rec.chain_position,
                    message=(
                        f"Tampered record at position {rec.chain_position}: "
                        f"record_hash mismatch."
                    ),
                )
            p_recalc = payload_digest(rec.payload)
            if p_recalc != rec.payload_hash:
                return ChainVerificationResult(
                    valid=False,
                    records_verified=rec.chain_position,
                    first_tampered_position=rec.chain_position,
                    message=(
                        f"Tampered payload at position {rec.chain_position}: "
                        f"payload_hash mismatch."
                    ),
                )
            expected_prev = rec.record_hash

        return ChainVerificationResult(
            valid=True,
            records_verified=len(records),
            message=f"Chain intact: {len(records)} records verified.",
        )

    def get_chain(self, entity_id: str, limit: int = 50, offset: int = 0) -> List[ProvenanceRecord]:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        rows = (
            db.query(ProvenanceChainRow)
            .filter(ProvenanceChainRow.entity_id == entity_id)
            .order_by(ProvenanceChainRow.chain_position.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [_row_to_record(r) for r in rows]

    def get_record(self, record_id: str) -> Optional[ProvenanceRecord]:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        row = db.get(ProvenanceChainRow, record_id)
        return _row_to_record(row) if row else None

    def get_proof(self, task_id: str, entity_id: Optional[str] = None) -> TaskProvenanceProof:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        q = db.query(ProvenanceChainRow)
        if entity_id:
            q = q.filter(ProvenanceChainRow.entity_id == entity_id)
        rows = q.order_by(ProvenanceChainRow.chain_position.asc()).all()
        matched = []
        resolved_entity = entity_id or "default"
        for row in rows:
            try:
                payload = json.loads(row.payload)
            except json.JSONDecodeError:
                continue
            if payload.get("task_id") == task_id:
                matched.append(_row_to_record(row))
                resolved_entity = row.entity_id
        verification = self.verify_chain(resolved_entity)
        proof_hash = sha256_text("".join(r.record_hash for r in matched)) if matched else ""
        return TaskProvenanceProof(
            task_id=task_id,
            entity_id=resolved_entity,
            records=matched,
            verification=verification,
            proof_hash=proof_hash,
        )

    def chain_length(self, entity_id: str) -> int:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        return (
            db.query(ProvenanceChainRow)
            .filter(ProvenanceChainRow.entity_id == entity_id)
            .count()
        )

    def _load_all(self, entity_id: str) -> List[ProvenanceRecord]:
        from app.db.models import ProvenanceChainRow

        db = self._require_db()
        rows = (
            db.query(ProvenanceChainRow)
            .filter(ProvenanceChainRow.entity_id == entity_id)
            .order_by(ProvenanceChainRow.chain_position.asc())
            .all()
        )
        return [_row_to_record(r) for r in rows]

    def _require_db(self):
        if self._db is not None:
            return self._db
        from app.db.session import session_scope

        raise RuntimeError(
            "HashChain requires a database session; use HashChain(db) or session_scope()"
        )


def append_with_session(record_type: str, payload: dict, entity_id: str) -> ProvenanceRecord:
    """Convenience for hooks outside FastAPI request cycle."""
    from app.db.session import session_scope

    with session_scope() as db:
        return HashChain(db).append(record_type, payload, entity_id)
