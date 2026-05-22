"""Ingest QA-passing task outcomes into the Intelligence Exchange."""

from __future__ import annotations

import logging
import re
import uuid
from typing import Any, Dict, Optional

from services.luma.intelligence_exchange import (
    QA_INGEST_THRESHOLD,
    ExchangeRecord,
)
from services.provenance.hash_utils import payload_digest, sha256_text
from services.qa.models import QAVerdict

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.\w+")
_PRICE_RE = re.compile(r"\$[\d,.]+|\d+\s*(aud|usd)", re.I)


def _task_dict(task) -> Dict[str, Any]:
    if isinstance(task, dict):
        return task
    return {
        "id": getattr(task, "id", None) or getattr(task, "task_id", ""),
        "task_type": getattr(task, "task_type", "content"),
        "tenant": getattr(task, "tenant", None),
        "result": getattr(task, "result", "") or "",
        "title": getattr(task, "title", ""),
        "metadata": getattr(task, "metadata", {}) or {},
    }


def _profile_context(task: Dict[str, Any], profile_id: Optional[str] = None) -> Dict[str, str]:
    pid = profile_id or task.get("tenant") or task.get("profile_id") or "default"
    industry = "general"
    location = "unknown"
    business_size = "smb"
    try:
        from services.business_dna_service import load_profile

        dna = load_profile(pid)
        industry = (dna.industry or "general").lower()
        loc = ""
        if getattr(dna, "locations_served", None):
            loc = dna.locations_served[0] if dna.locations_served else ""
        if loc:
            location = _city_only(str(loc))
        size = getattr(dna, "target_business_size", None) or getattr(dna, "employee_count_range", None)
        if size:
            business_size = _size_bucket(str(size))
    except Exception:
        meta = task.get("metadata") or {}
        industry = str(meta.get("industry", industry)).lower()
        location = _city_only(str(meta.get("location", location)))
    return {
        "profile_id": pid,
        "industry": industry,
        "location": location,
        "business_size": business_size,
    }


def _city_only(text: str) -> str:
    t = text.strip().lower()
    if not t or t == "unknown":
        return "unknown"
    parts = [p.strip() for p in re.split(r"[,/]", t) if p.strip()]
    return parts[0] if parts else t


def _size_bucket(raw: str) -> str:
    digits = re.findall(r"\d+", raw)
    if not digits:
        return "smb"
    n = int(digits[0])
    if n < 10:
        return "micro"
    if n < 50:
        return "smb"
    if n < 250:
        return "mid"
    return "enterprise"


def _cpl_bucket(cpl: float) -> str:
    if cpl <= 0:
        return "unknown"
    if cpl < 20:
        return "<$20"
    if cpl < 50:
        return "$20-50"
    if cpl < 100:
        return "$50-100"
    return "$100+"


def _strip_pii_text(text: str) -> str:
    t = _EMAIL_RE.sub("[email]", text or "")
    t = _PRICE_RE.sub("[price]", t)
    return t


def _subject_features(text: str) -> Dict[str, Any]:
    clean = _strip_pii_text(text)
    words = clean.split()
    return {
        "subject_word_count": len(words[:20]),
        "subject_is_question": "?" in clean[:120],
        "has_personalisation_signal": bool(
            re.search(r"\b(your|noticed|saw|recent|congratulations)\b", clean, re.I)
        ),
    }


def _build_cold_email_metrics(task: Dict[str, Any], outcome: Dict[str, Any]) -> Dict[str, Any]:
    body = task.get("result") or task.get("body") or ""
    subj = outcome.get("subject") or task.get("title") or body.split("\n")[0][:80]
    replied = bool(outcome.get("replied"))
    meeting = bool(outcome.get("meeting_booked"))
    days = outcome.get("days_to_reply")
    metrics = {
        **_subject_features(subj),
        "reply_rate": 1.0 if replied else 0.0,
        "meeting_rate": 1.0 if meeting else 0.0,
        "days_to_reply": days,
        "outreach_angle": outcome.get("outreach_angle") or outcome.get("angle") or "general",
    }
    if outcome.get("open_rate") is not None:
        metrics["open_rate"] = float(outcome["open_rate"])
    return metrics


def _build_seo_metrics(task: Dict[str, Any], outcome: Dict[str, Any]) -> Dict[str, Any]:
    rc = outcome.get("ranking_change") or {}
    positions = [v for v in rc.values() if isinstance(v, (int, float))]
    improvement = max(positions) if positions else float(outcome.get("traffic_change", 0))
    meta = task.get("metadata") or {}
    return {
        "keyword_difficulty_bucket": outcome.get("keyword_difficulty_bucket") or "medium",
        "content_type": meta.get("content_type") or outcome.get("content_type") or "service",
        "page_type": meta.get("page_type") or outcome.get("page_type") or "service",
        "weeks_to_first_change": int(outcome.get("weeks_to_rank", meta.get("weeks", 4))),
        "ranking_improvement_positions": improvement,
    }


def _build_ads_metrics(task: Dict[str, Any], outcome: Dict[str, Any]) -> Dict[str, Any]:
    cpl = float(outcome.get("cpl_after") or outcome.get("cpl_before") or 0)
    waste = float(outcome.get("waste_rate", outcome.get("waste_saved", 0)))
    if waste <= 1 and outcome.get("cpl_before") and outcome.get("cpl_after"):
        waste = max(0.0, 1.0 - (outcome["cpl_after"] / max(outcome["cpl_before"], 1)))
    return {
        "cpl_bucket": _cpl_bucket(cpl),
        "waste_rate": min(1.0, waste) if waste <= 1 else min(1.0, waste / 100.0),
        "campaign_age": outcome.get("campaign_age") or "established",
    }


def _build_lead_metrics(task: Dict[str, Any], outcome: Dict[str, Any]) -> Dict[str, Any]:
    meta = task.get("metadata") or {}
    outcome_label = "meeting" if outcome.get("meeting_booked") else (
        "reply" if outcome.get("replied") else "no_reply"
    )
    return {
        "fit_score": float(meta.get("fit_score") or outcome.get("fit_score") or 0),
        "outcome": outcome_label,
        "trigger_event": meta.get("trigger_event") or outcome.get("trigger_event") or "none",
        "icp_signals": meta.get("icp_signals") or [],
    }


class ExchangeDataIngestion:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def ingest_after_qa(
        self,
        qa_verdict: QAVerdict,
        task,
        *,
        profile_id: Optional[str] = None,
        outcome: Optional[Dict[str, Any]] = None,
    ) -> Optional[ExchangeRecord]:
        if qa_verdict.qa_score < QA_INGEST_THRESHOLD:
            logger.debug(
                "Exchange skip task %s: qa_score %.2f < %.2f",
                qa_verdict.task_id,
                qa_verdict.qa_score,
                QA_INGEST_THRESHOLD,
            )
            return None

        t = _task_dict(task)
        ctx = _profile_context(t, profile_id)
        odata = outcome or self._load_outcome(qa_verdict.task_id) or {}
        task_type = (qa_verdict.task_type or t.get("task_type") or "content").lower()

        data_type, metrics = self._extract_metrics(task_type, t, odata)
        if not data_type or not metrics:
            return None

        prov_hash = payload_digest(
            {"task_id": qa_verdict.task_id, "data_type": data_type, "metrics": metrics}
        )

        record = ExchangeRecord(
            id=str(uuid.uuid4()),
            task_id=qa_verdict.task_id,
            data_type=data_type,
            tier="internal",
            qa_score=qa_verdict.qa_score,
            industry=ctx["industry"],
            location=ctx["location"],
            business_size=ctx["business_size"],
            metrics=metrics,
            provenance_hash=prov_hash,
            profile_id=ctx["profile_id"],
        )

        if self._db is not None:
            from services.exchange.exchange_store import save_record

            save_record(self._db, record)
        return record

    def _extract_metrics(
        self,
        task_type: str,
        task: Dict[str, Any],
        outcome: Dict[str, Any],
    ) -> tuple[Optional[str], Optional[Dict[str, Any]]]:
        if task_type in ("cold_email", "email_draft", "outreach", "lead_gen"):
            if task_type == "lead_gen" and not outcome:
                meta = task.get("metadata") or {}
                return "lead_qualification", _build_lead_metrics(task, {
                    "fit_score": meta.get("fit_score", 7),
                    "replied": False,
                    "meeting_booked": False,
                })
            return "cold_email", _build_cold_email_metrics(task, outcome)
        if task_type in ("seo", "seo_audit", "content"):
            if outcome.get("ranking_change") or outcome.get("traffic_change") is not None:
                return "seo", _build_seo_metrics(task, outcome)
        if task_type in ("ads", "ads_audit", "google_ads"):
            return "google_ads", _build_ads_metrics(task, outcome)
        if task_type in ("lead_scoring", "lead_qualification"):
            return "lead_qualification", _build_lead_metrics(task, outcome)
        return None, None

    @staticmethod
    def _load_outcome(task_id: str) -> Dict[str, Any]:
        try:
            from services.qa.performance_tracker import PerformanceTracker

            p = PerformanceTracker._path(task_id)  # noqa: SLF001
            if p.is_file():
                import json

                return json.loads(p.read_text(encoding="utf-8")).get("data", {})
        except Exception:
            pass
        return {}
