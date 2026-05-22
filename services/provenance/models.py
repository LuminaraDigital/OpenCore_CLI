"""Provenance domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional

RecordType = Literal[
    "task_created",
    "task_completed",
    "validation_verdict",
    "credit_awarded",
    "approval_resolved",
    "qa_finding",
]


@dataclass
class ProvenanceRecord:
    record_id: str
    entity_id: str
    chain_position: int
    record_type: str
    payload_hash: str
    payload: Dict[str, Any]
    previous_hash: str
    record_hash: str
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "entity_id": self.entity_id,
            "chain_position": self.chain_position,
            "record_type": self.record_type,
            "payload_hash": self.payload_hash,
            "payload": self.payload,
            "previous_hash": self.previous_hash,
            "record_hash": self.record_hash,
            "created_at": self.created_at,
        }


@dataclass
class ChainVerificationResult:
    valid: bool
    records_verified: int
    first_tampered_position: Optional[int] = None
    message: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "records_verified": self.records_verified,
            "first_tampered_position": self.first_tampered_position,
            "message": self.message,
        }


@dataclass
class TaskProvenanceProof:
    task_id: str
    entity_id: str
    records: List[ProvenanceRecord]
    verification: ChainVerificationResult
    proof_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "entity_id": self.entity_id,
            "records": [r.to_dict() for r in self.records],
            "verification": self.verification.to_dict(),
            "proof_hash": self.proof_hash,
        }


@dataclass
class LumaLedgerEntry:
    """Credit award event for provenance hooks."""

    task_id: str
    employee_name: str
    credits: int
    profile_id: str
    task_type: str = "content"


@dataclass
class ProvenanceReport:
    profile_id: str
    start_date: str
    end_date: str
    markdown: str
    report_hash: str
    chain_valid: bool
    records_verified: int
    total_tasks: int
    total_credits: int
    generated_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "profile_id": self.profile_id,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "markdown": self.markdown,
            "report_hash": self.report_hash,
            "chain_valid": self.chain_valid,
            "records_verified": self.records_verified,
            "total_tasks": self.total_tasks,
            "total_credits": self.total_credits,
            "generated_at": self.generated_at,
        }
