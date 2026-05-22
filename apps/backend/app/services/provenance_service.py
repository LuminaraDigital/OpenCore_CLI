"""Backend provenance API orchestration."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from services.provenance.hash_chain import HashChain
from services.provenance.provenance_report import ProvenanceReporter, load_latest_report
from services.provenance.provenance_hooks import resolve_entity_id


class ProvenanceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self._chain = HashChain(db)

    def get_chain(
        self, profile_id: str, limit: int = 50, offset: int = 0
    ) -> Dict[str, Any]:
        records = self._chain.get_chain(profile_id, limit=limit, offset=offset)
        total = self._chain.chain_length(profile_id)
        return {
            "entity_id": profile_id,
            "total": total,
            "offset": offset,
            "limit": limit,
            "records": [r.to_dict() for r in records],
        }

    def verify(self, profile_id: str) -> Dict[str, Any]:
        return self._chain.verify_chain(profile_id).to_dict()

    def get_task_records(self, task_id: str, profile_id: Optional[str] = None) -> Dict[str, Any]:
        proof = self._chain.get_proof(task_id, entity_id=profile_id)
        return proof.to_dict()

    def get_task_proof(self, task_id: str, profile_id: Optional[str] = None) -> Dict[str, Any]:
        return self.get_task_records(task_id, profile_id)

    def generate_report(
        self,
        profile_id: str,
        start_date: date,
        end_date: date,
    ) -> Dict[str, Any]:
        report = ProvenanceReporter(self.db).generate_client_report(
            profile_id, start_date, end_date
        )
        return report.to_dict()

    def get_latest_report(self, profile_id: str) -> Optional[Dict[str, Any]]:
        return load_latest_report(profile_id)
