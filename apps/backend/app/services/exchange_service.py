"""Intelligence Exchange API orchestration."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from services.exchange.benchmark_engine import BenchmarkEngine
from services.exchange.competitive_intelligence import CompetitiveIntelligence
from services.exchange.data_ingestion import ExchangeDataIngestion
from services.exchange.exchange_store import count_records, list_records, query_records
from services.exchange.models import BenchmarkFilters


class ExchangeService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ingest_task(self, task_id: str, profile_id: Optional[str] = None) -> Dict[str, Any]:
        from services.qa.qa_evaluator import QAEvaluator
        from services.qa.performance_tracker import PerformanceTracker

        task = self._load_task(task_id)
        if not task:
            return {"success": False, "error": "task_not_found"}
        outcome = PerformanceTracker()._load(task_id) if hasattr(PerformanceTracker, "_load") else {}
        try:
            import json
            from services.qa.performance_tracker import _path

            p = _path(task_id)
            if p.is_file():
                outcome = json.loads(p.read_text(encoding="utf-8")).get("data", {})
        except Exception:
            outcome = {}

        verdict = QAEvaluator().evaluate_retroactively(
            task_id,
            task.get("result") or "",
            task.get("task_type") or "content",
            outcome or None,
            employee_name=task.get("assignee"),
        )
        record = ExchangeDataIngestion(self.db).ingest_after_qa(
            verdict, task, profile_id=profile_id or task.get("tenant"), outcome=outcome
        )
        if not record:
            return {
                "success": False,
                "reason": "quality_gate_or_unsupported_type",
                "qa_score": verdict.qa_score,
            }
        return {"success": True, "record": record.to_dict()}

    def list_records(self, limit: int = 50, offset: int = 0, data_type: Optional[str] = None):
        rows = list_records(self.db, limit=limit, offset=offset, data_type=data_type)
        return {
            "total": count_records(self.db),
            "records": [r.anonymised_preview() for r in rows],
        }

    def get_benchmarks(
        self,
        *,
        data_type: Optional[str] = None,
        industry: Optional[str] = None,
        location: Optional[str] = None,
        business_size: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        filters = BenchmarkFilters(
            industry=industry,
            location=location,
            business_size=business_size,
            date_range=(start_date, end_date) if start_date and end_date else None,
        )
        engine = BenchmarkEngine(self.db)
        benchmarks = engine.list_benchmarks(filters, data_type=data_type)
        return {
            "benchmarks": [b.to_dict() for b in benchmarks],
            "filters": {
                "industry": industry,
                "location": location,
                "business_size": business_size,
            },
        }

    def compare(self, profile_id: str, *, create_task: bool = True) -> Dict[str, Any]:
        ci = CompetitiveIntelligence(self.db)
        comparison = ci.compare_client_to_peers(profile_id)
        task_id = None
        if create_task and comparison.improvement_areas:
            task_id = ci.suggest_kanban_task(comparison, profile_id)
        data = comparison.to_dict()
        data["suggested_task_id"] = task_id
        return data

    def coverage(self) -> Dict[str, Any]:
        records = query_records(self.db)
        heatmap: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        industries: Counter = Counter()
        types: Counter = Counter()
        for r in records:
            heatmap[r.industry][r.location] += 1
            industries[r.industry] += 1
            types[r.data_type] += 1
        gaps = []
        for ind, locs in heatmap.items():
            for loc, cnt in locs.items():
                if cnt < 5:
                    gaps.append({"industry": ind, "location": loc, "count": cnt, "status": "growing"})
        return {
            "total_records": len(records),
            "by_industry": dict(industries),
            "by_data_type": dict(types),
            "heatmap": {k: dict(v) for k, v in heatmap.items()},
            "coverage_gaps": gaps,
        }

    def quality_distribution(self) -> Dict[str, Any]:
        records = query_records(self.db)
        buckets = {"excellent": 0, "good": 0, "fair": 0}
        scores: List[float] = []
        for r in records:
            scores.append(r.qa_score)
            if r.qa_score >= 0.85:
                buckets["excellent"] += 1
            elif r.qa_score >= 0.7:
                buckets["good"] += 1
            else:
                buckets["fair"] += 1
        avg = sum(scores) / len(scores) if scores else 0.0
        return {"buckets": buckets, "avg_qa_score": round(avg, 3), "total": len(records)}

    def overview(self) -> Dict[str, Any]:
        latest = list_records(self.db, limit=10)
        cov = self.coverage()
        qual = self.quality_distribution()
        ranked = sorted(cov["by_data_type"].items(), key=lambda x: -x[1])
        return {
            "total_records": cov["total_records"],
            "quality": qual,
            "coverage": cov,
            "most_valuable_data_types": [{"type": t, "count": c} for t, c in ranked],
            "latest_ingestion": [r.anonymised_preview() for r in latest],
        }

    @staticmethod
    def _load_task(task_id: str) -> Optional[Dict[str, Any]]:
        try:
            from services.kanban.kanban_db import KanbanDB

            tasks = KanbanDB().get_tasks(limit=500)
            for t in tasks:
                if t.get("id") == task_id:
                    return t
        except Exception:
            pass
        return {"id": task_id, "task_type": "cold_email", "tenant": "default", "result": ""}
