"""Client-facing provenance reports."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import List, Optional

from hermes_constants import get_hermes_home

from services.provenance.hash_chain import HashChain
from services.provenance.hash_utils import sha256_text
from services.provenance.models import ProvenanceRecord, ProvenanceReport


def _reports_dir() -> Path:
    p = get_hermes_home() / "provenance" / "reports"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _save_latest(profile_id: str, report: ProvenanceReport) -> None:
    f = _reports_dir() / f"{profile_id}_latest.json"
    f.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")


def load_latest_report(profile_id: str) -> Optional[dict]:
    f = _reports_dir() / f"{profile_id}_latest.json"
    if not f.is_file():
        return None
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


class ProvenanceReporter:
    def __init__(self, db_session) -> None:
        self._chain = HashChain(db_session)

    def generate_client_report(
        self,
        profile_id: str,
        start_date: date,
        end_date: date,
    ) -> ProvenanceReport:
        verification = self._chain.verify_chain(profile_id)
        records = self._chain._load_all(profile_id)  # noqa: SLF001
        filtered = [
            r
            for r in records
            if start_date.isoformat() <= r.created_at[:10] <= end_date.isoformat()
        ]

        tasks = self._group_by_task(filtered)
        total_credits = sum(
            int(r.payload.get("credits") or r.payload.get("luma_credits") or 0)
            for r in filtered
            if r.record_type == "credit_awarded"
        )
        report_hash = sha256_text("".join(r.record_hash for r in filtered))

        md = self._render_markdown(
            profile_id,
            start_date,
            end_date,
            tasks,
            verification,
            report_hash,
            total_credits,
        )
        report = ProvenanceReport(
            profile_id=profile_id,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
            markdown=md,
            report_hash=report_hash,
            chain_valid=verification.valid,
            records_verified=verification.records_verified,
            total_tasks=len(tasks),
            total_credits=total_credits,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        _save_latest(profile_id, report)
        return report

    def _group_by_task(self, records: List[ProvenanceRecord]) -> dict:
        tasks: dict = {}
        for r in records:
            tid = r.payload.get("task_id") or f"no-task-{r.chain_position}"
            tasks.setdefault(tid, []).append(r)
        return tasks

    def _render_markdown(
        self,
        profile_id: str,
        start_date: date,
        end_date: date,
        tasks: dict,
        verification,
        report_hash: str,
        total_credits: int,
    ) -> str:
        status = "✓ Verified" if verification.valid else "✗ Tampered"
        lines = [
            f"# Luminara Provenance Report",
            "",
            f"**Client / profile:** {profile_id}",
            f"**Period:** {start_date.isoformat()} → {end_date.isoformat()}",
            f"**Tasks with provenance:** {len(tasks)}",
            f"**Total LUMA credits awarded:** {total_credits}",
            f"**Chain status:** {status}",
            "",
            "## Verification Summary",
            "",
            f"- Records in range: {sum(len(v) for v in tasks.values())}",
            f"- Full chain check: {verification.message}",
            f"- **Report hash:** `{report_hash}`",
            "",
            "## Task-by-Task Provenance",
            "",
        ]
        for task_id, recs in sorted(tasks.items()):
            lines.append(f"### Task `{task_id}`")
            for r in recs:
                summary = self._one_line_summary(r)
                lines.append(
                    f"- **{r.created_at}** · `{r.record_type}` · {summary} · `…{r.record_hash[:12]}`"
                )
            lines.append("")
        lines.extend(
            [
                "## Methodology",
                "",
                "Each action is appended to a per-client SHA-256 hash chain. "
                "Altering any record breaks verification for that position and all "
                "subsequent links. Payloads store metadata and content hashes only — "
                "not raw client data or full agent outputs.",
                "",
            ]
        )
        return "\n".join(lines)

    def _one_line_summary(self, r: ProvenanceRecord) -> str:
        p = r.payload
        if r.record_type == "task_created":
            return f"created by {p.get('assignee', 'agent')}"
        if r.record_type == "task_completed":
            return f"completed · consensus {p.get('validator_consensus', 'n/a')}"
        if r.record_type == "validation_verdict":
            return f"verdict {p.get('final_verdict')} ({p.get('consensus_score')})"
        if r.record_type == "credit_awarded":
            return f"+{p.get('credits', 0)} LUMA to {p.get('employee_name')}"
        if r.record_type == "approval_resolved":
            return f"approval {p.get('verdict')} by {p.get('editor')}"
        if r.record_type == "qa_finding":
            return f"QA score {p.get('qa_score')}"
        return r.record_type.replace("_", " ")
