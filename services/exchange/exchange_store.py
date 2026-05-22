"""SQLite persistence for exchange records."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from services.luma.intelligence_exchange import ExchangeRecord


def row_to_record(row) -> ExchangeRecord:
    metrics = json.loads(row.metrics_json) if row.metrics_json else {}
    created = row.created_at
    if isinstance(created, str):
        created = datetime.fromisoformat(created.replace("Z", "+00:00"))
    return ExchangeRecord(
        id=row.id,
        task_id=row.task_id,
        data_type=row.data_type,
        tier=row.tier,
        qa_score=float(row.qa_score),
        industry=row.industry or "general",
        location=row.location or "unknown",
        business_size=row.business_size or "smb",
        metrics=metrics,
        provenance_hash=row.provenance_hash or "",
        profile_id=row.profile_id or "default",
        created_at=created,
    )


def save_record(db_session, record: ExchangeRecord) -> None:
    from app.db.models import ExchangeRecordRow

    existing = (
        db_session.query(ExchangeRecordRow)
        .filter(ExchangeRecordRow.task_id == record.task_id)
        .filter(ExchangeRecordRow.data_type == record.data_type)
        .first()
    )
    if existing:
        return
    row = ExchangeRecordRow(
        id=record.id,
        task_id=record.task_id,
        data_type=record.data_type,
        tier=record.tier,
        qa_score=record.qa_score,
        industry=record.industry,
        location=record.location,
        business_size=record.business_size,
        metrics_json=json.dumps(record.metrics, sort_keys=True),
        provenance_hash=record.provenance_hash,
        profile_id=record.profile_id,
        created_at=record.created_at,
    )
    db_session.add(row)
    db_session.commit()


def list_records(
    db_session,
    *,
    limit: int = 50,
    offset: int = 0,
    data_type: Optional[str] = None,
) -> List[ExchangeRecord]:
    from app.db.models import ExchangeRecordRow

    q = db_session.query(ExchangeRecordRow).order_by(ExchangeRecordRow.created_at.desc())
    if data_type:
        q = q.filter(ExchangeRecordRow.data_type == data_type)
    rows = q.offset(offset).limit(limit).all()
    return [row_to_record(r) for r in rows]


def query_records(
    db_session,
    *,
    data_type: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    business_size: Optional[str] = None,
    profile_id: Optional[str] = None,
    date_start: Optional[datetime] = None,
    date_end: Optional[datetime] = None,
) -> List[ExchangeRecord]:
    from app.db.models import ExchangeRecordRow

    q = db_session.query(ExchangeRecordRow)
    if data_type:
        q = q.filter(ExchangeRecordRow.data_type == data_type)
    if industry:
        q = q.filter(ExchangeRecordRow.industry == industry)
    if location:
        q = q.filter(ExchangeRecordRow.location == location)
    if business_size:
        q = q.filter(ExchangeRecordRow.business_size == business_size)
    if profile_id:
        q = q.filter(ExchangeRecordRow.profile_id == profile_id)
    if date_start:
        q = q.filter(ExchangeRecordRow.created_at >= date_start)
    if date_end:
        q = q.filter(ExchangeRecordRow.created_at <= date_end)
    rows = q.all()
    return [row_to_record(r) for r in rows]


def count_records(db_session) -> int:
    from app.db.models import ExchangeRecordRow

    return db_session.query(ExchangeRecordRow).count()
