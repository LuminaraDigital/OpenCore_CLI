"""Apply QA findings and outcomes to employee SOUL.md corrective section."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from hermes_constants import get_hermes_home

from services.qa.models import DriftReport, OutcomeRecord, QAVerdict
from services.swarms.soul_manager import soul_path

logger = logging.getLogger(__name__)

# Read first at session start — prepended entries are newest.
CORRECTIVE_SECTION = "## QA Correctives (read first at session start)"


def _updates_log() -> Path:
    p = get_hermes_home() / "qa" / "soul_updates.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _log_update(employee_name: str, task_id: str, kind: str, snippet: str) -> None:
    entry = {
        "at": datetime.now(timezone.utc).isoformat(),
        "employee_name": employee_name,
        "task_id": task_id,
        "kind": kind,
        "snippet": snippet[:500],
    }
    with _updates_log().open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")


class SoulUpdater:
    def update_soul_from_outcome(
        self,
        employee_name: str,
        task_id: str,
        outcome: OutcomeRecord,
    ) -> bool:
        """Inject outcome learnings at the top of the corrective section."""
        positive = bool(outcome.data.get("positive"))
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        otype = outcome.outcome_type

        if positive:
            detail = self._positive_detail(outcome)
            block = (
                f"### ✅ What worked — {stamp}\n"
                f"- **Task:** `{task_id}` ({otype})\n"
                f"- **Do more of this:** {detail}\n"
            )
            kind = "positive_example"
        else:
            detail = self._negative_detail(outcome)
            block = (
                f"### ⚠️ Anti-pattern — {stamp}\n"
                f"- **Task:** `{task_id}` ({otype})\n"
                f"- **Avoid:** {detail}\n"
            )
            kind = "anti_pattern"

        self._prepend_corrective(employee_name, block)
        _log_update(employee_name, task_id, kind, block)
        return True

    def update_soul_from_qa(
        self,
        employee_name: str,
        drift_report: DriftReport,
        qa_findings: List[QAVerdict],
    ) -> bool:
        if drift_report.drift_type == "stable" and not qa_findings:
            return False

        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        lines = [
            f"### Weekly QA — {stamp}",
            f"- **Drift:** {drift_report.drift_type} (magnitude {drift_report.magnitude:.2f})",
        ]
        if drift_report.trigger_actions:
            lines.append(f"- **Adjust:** {', '.join(drift_report.trigger_actions)}")
        for v in qa_findings[:3]:
            if v.findings:
                lines.append(f"- `{v.task_id}`: {v.findings[0][:180]}")
        block = "\n".join(lines) + "\n"
        self._prepend_corrective(employee_name, block)
        _log_update(employee_name, "weekly-qa", "drift_audit", block)
        return True

    def apply_finding_to_soul(
        self,
        employee_name: str,
        task_id: str,
        finding: str,
        *,
        anti_pattern: bool = False,
    ) -> bool:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        if anti_pattern:
            block = f"### ⚠️ Anti-pattern — {stamp}\n- **Task:** `{task_id}`\n- **Avoid:** {finding}\n"
            kind = "anti_pattern"
        else:
            block = f"### ✅ What worked — {stamp}\n- **Task:** `{task_id}`\n- **Do more of this:** {finding}\n"
            kind = "positive_example"
        self._prepend_corrective(employee_name, block)
        _log_update(employee_name, task_id, kind, finding)
        return True

    def list_recent_updates(self, employee_name: str, limit: int = 20) -> List[dict]:
        log = _updates_log()
        if not log.is_file():
            return []
        rows = []
        for line in log.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("employee_name") == employee_name:
                rows.append(row)
        return rows[-limit:][::-1]

    def _prepend_corrective(self, employee_name: str, block: str) -> None:
        path = soul_path(employee_name)
        if not path.is_file():
            from services.swarms.soul_manager import ensure_agent_identities

            ensure_agent_identities()

        text = path.read_text(encoding="utf-8")
        text = self._inject_block(text, block.strip() + "\n")
        path.write_text(text, encoding="utf-8")

    def _inject_block(self, text: str, block: str) -> str:
        if CORRECTIVE_SECTION in text:
            head, rest = text.split(CORRECTIVE_SECTION, 1)
            rest = rest.lstrip("\n")
            next_h2 = rest.find("\n## ")
            if next_h2 == -1:
                section_body, tail = rest, ""
            else:
                section_body, tail = rest[:next_h2], rest[next_h2:]
            section_body = block + ("\n\n" + section_body.strip() if section_body.strip() else "")
            return f"{head}{CORRECTIVE_SECTION}\n\n{section_body}{tail}"
        insert_at = text.find("## Learned Patterns")
        if insert_at == -1:
            insert_at = len(text)
        return (
            text[:insert_at].rstrip()
            + f"\n\n{CORRECTIVE_SECTION}\n\n{block}\n"
            + text[insert_at:]
        )

    def _positive_detail(self, outcome: OutcomeRecord) -> str:
        d = outcome.data
        if outcome.outcome_type == "email":
            parts = []
            if d.get("replied"):
                parts.append("prospect replied")
            if d.get("meeting_booked"):
                parts.append("meeting booked")
            if d.get("days_to_reply") is not None:
                parts.append(f"reply in {d['days_to_reply']} days")
            return ", ".join(parts) or "positive email engagement"
        if outcome.outcome_type == "seo":
            return f"traffic change {d.get('traffic_change', 0):+.1%}"
        if outcome.outcome_type == "ads":
            return f"waste saved ${d.get('waste_saved', 0):.0f}, CPL improved"
        return "client reported satisfaction with deliverable"

    def _negative_detail(self, outcome: OutcomeRecord) -> str:
        d = outcome.data
        if outcome.outcome_type == "email":
            return "approved outreach that generated no reply — increase specificity and proof points"
        if outcome.outcome_type == "seo":
            return "recommendations did not move traffic — verify keyword intent and technical fixes"
        if outcome.outcome_type == "ads":
            return "CPL did not improve — revisit targeting and negative keywords"
        return "deliverable did not perform — tighten validation before approval"
