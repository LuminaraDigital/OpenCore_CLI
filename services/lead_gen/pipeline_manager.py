"""Lead pipeline stage management."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.db import repositories as repo
from app.db.models import Lead

from services.lead_gen.models import STAGE_TO_DB_STATUS, PipelineStage

PIPELINE_STAGES: List[PipelineStage] = [
    "RESEARCHED",
    "DRAFTED",
    "APPROVED",
    "SENT",
    "REPLIED",
    "SCORED",
    "MEETING_BOOKED",
    "CLOSED",
]


class PipelineManager:
    def __init__(self, db: Session) -> None:
        self.db = db

    def move_to_stage(
        self, lead_id: str, new_stage: PipelineStage, notes: Optional[str] = None
    ) -> Lead:
        status = STAGE_TO_DB_STATUS.get(new_stage, new_stage.lower())
        fields: Dict[str, Any] = {"status": status}
        if notes:
            lead = repo.get_lead(self.db, lead_id)
            existing = lead.research_notes if lead and lead.research_notes else ""
            fields["research_notes"] = f"{existing}\n\n[Stage {new_stage}] {notes}".strip()
        row = repo.update_lead(self.db, lead_id, **fields)
        if not row:
            raise ValueError(f"Lead not found: {lead_id}")
        return row

    def get_pipeline_summary(self, profile_id: str) -> Dict[str, int]:
        leads = repo.list_leads(self.db, profile_id=profile_id)
        summary = {stage: 0 for stage in PIPELINE_STAGES}
        summary["LOST"] = 0
        for lead in leads:
            stage_key = lead.status.upper().replace("-", "_")
            if stage_key in summary:
                summary[stage_key] += 1
            elif lead.status == "new":
                summary["RESEARCHED"] += 1
            else:
                summary["RESEARCHED"] += 1
        return summary

    def get_leads_requiring_attention(self, profile_id: Optional[str] = None) -> List[Lead]:
        """Leads with replies not yet scored."""
        leads = repo.list_leads(self.db, profile_id=profile_id)
        out: List[Lead] = []
        for lead in leads:
            if lead.status in (STAGE_TO_DB_STATUS["REPLIED"], "replied"):
                if lead.conversation_log:
                    try:
                        data = json.loads(lead.conversation_log)
                        if not data.get("scored"):
                            out.append(lead)
                    except json.JSONDecodeError:
                        out.append(lead)
                else:
                    out.append(lead)
        return out

    def save_conversation_score(self, lead_id: str, score_dict: Dict[str, Any]) -> None:
        lead = repo.get_lead(self.db, lead_id)
        log: Dict[str, Any] = {}
        if lead and lead.conversation_log:
            try:
                log = json.loads(lead.conversation_log)
            except json.JSONDecodeError:
                log = {"transcript": lead.conversation_log}
        log["score"] = score_dict
        log["scored"] = True
        repo.update_lead(
            self.db,
            lead_id,
            conversation_log=json.dumps(log),
            status=STAGE_TO_DB_STATUS["SCORED"],
        )

    def save_email_sequence(self, lead_id: str, sequence: List[Dict[str, Any]]) -> None:
        lead = repo.get_lead(self.db, lead_id)
        log: Dict[str, Any] = {}
        if lead and lead.research_notes:
            try:
                log = json.loads(lead.research_notes)
            except json.JSONDecodeError:
                log = {"notes": lead.research_notes}
        log["email_sequence"] = sequence
        repo.update_lead(self.db, lead_id, research_notes=json.dumps(log))
