"""Weekly intelligence, anomalies, action queue."""



from __future__ import annotations



from typing import Any, Dict, List, Optional



from sqlalchemy.orm import Session



from app.db import repositories as repo

from app.db.models import ApprovalType

from app.services.approval_service import ApprovalService





class IntelligenceService:

    def __init__(self, db: Session) -> None:

        self.db = db



    def run_weekly(self, profile_id: Optional[str] = None) -> Dict[str, Any]:

        from services import business_dna_service as dna_svc

        from services.marketing_intelligence import MarketingIntelligenceEngine



        if not profile_id:

            profiles = dna_svc.list_profiles()

            if not profiles:

                raise ValueError("No Business DNA profiles found")

            profile_id = profiles[0].profile_id



        from services.luminara_honest import use_demo_fixtures

        engine = MarketingIntelligenceEngine(demo_mode=use_demo_fixtures())

        weekly = engine.run_weekly_analysis(profile_id)



        report = repo.save_report(

            self.db,

            profile_id=profile_id,

            content_md=weekly.markdown,

            report_type="weekly_intel",

        )

        weekly.report_id = report.id



        for action in weekly.actions:

            repo.add_action_item(

                self.db,

                profile_id=profile_id,

                type=action.type.lower(),

                title=action.title,

                description=action.description,

                impact_score=action.priority_score,

            )



        profile = dna_svc.load_profile(profile_id)

        approval_svc = ApprovalService(self.db)

        approval = approval_svc.create_approval(

            ApprovalType.GENERATE_REPORT.value,

            title=f"Weekly intelligence — {profile.identity.business_name}",

            description="Weekly marketing intelligence report",

            payload={"profile_id": profile_id, "report_id": report.id},

            profile_id=profile_id,

        )

        approval_svc.auto_approve_if_eligible(approval, profile)

        if approval.status == "approved":

            approval_svc.execute_approved_action(approval, actor="scheduler")



        return {

            "report_id": report.id,

            "profile_id": profile_id,

            "approval_id": approval.id,

            "actions_created": len(weekly.actions),

            "drafts_created": len(weekly.drafts),

        }



    def latest_report(self, profile_id: Optional[str] = None) -> Optional[Dict[str, Any]]:

        row = repo.latest_report(self.db, profile_id=profile_id)

        if not row:

            return None

        return {

            "id": row.id,

            "profile_id": row.profile_id,

            "report_type": row.report_type,

            "content_md": row.content_md,

            "created_at": row.created_at.isoformat(),

        }



    def action_queue(self, profile_id: Optional[str] = None) -> List[Dict[str, Any]]:

        items = repo.list_action_queue(self.db, profile_id=profile_id)

        return [

            {

                "id": i.id,

                "profile_id": i.profile_id,

                "type": i.type,

                "title": i.title,

                "description": i.description,

                "impact_score": i.impact_score,

                "status": i.status,

                "created_at": i.created_at.isoformat(),

            }

            for i in items

        ]



    def dismiss_action(self, action_id: str) -> bool:

        return repo.dismiss_action(self.db, action_id)



    def morning_briefing(self, profile_id: Optional[str] = None) -> Dict[str, Any]:
        """Autonomous 8am-style briefing — real counts only."""
        from app.db import repositories as repo
        from app.services.leads_service import LeadsService
        from services.luminara_memory.store import append_session_note, format_memory_context

        if not profile_id:
            from services import business_dna_service as dna_svc

            profiles = dna_svc.list_profiles()
            profile_id = profiles[0].profile_id if profiles else "default"

        leads_svc = LeadsService(self.db)
        followups = leads_svc.process_due_followups(profile_id)
        pipeline = repo.pipeline_summary(self.db, profile_id=profile_id)
        actions = self.action_queue(profile_id)
        pending = repo.list_pending_approvals(self.db)
        pending_n = len(
            [a for a in pending if a.profile_id in (None, profile_id)]
        )
        mem = format_memory_context(profile_id)

        lines = [
            f"# Morning briefing — {profile_id}",
            "",
            f"- **Pending approvals:** {pending_n}",
            f"- **Open actions:** {len(actions)}",
            f"- **Follow-ups queued today:** {followups.get('queued', 0)}",
            "",
            "**Pipeline**",
        ]
        for stage, count in sorted(pipeline.items(), key=lambda x: -x[1]):
            if count:
                lines.append(f"- {stage}: {count}")
        if not any(pipeline.values()):
            lines.append("- _No leads in pipeline yet._")
        if mem:
            lines.append("")
            lines.append(mem)
        briefing_md = "\n".join(lines)
        append_session_note(profile_id, summary=briefing_md[:1200], session_id="morning_briefing")

        report = repo.save_report(
            self.db,
            profile_id=profile_id,
            content_md=briefing_md,
            report_type="morning_briefing",
        )
        return {
            "profile_id": profile_id,
            "report_id": report.id,
            "pending_approvals": pending_n,
            "open_actions": len(actions),
            "followups_queued": followups.get("queued", 0),
            "pipeline": pipeline,
            "briefing_md": briefing_md,
        }

    def anomalies(self, profile_id: Optional[str] = None) -> List[Dict[str, Any]]:

        from services import business_dna_service as dna_svc

        from services.marketing_intelligence.engine import MarketingIntelligenceEngine



        if not profile_id:

            profiles = dna_svc.list_profiles()

            profile_id = profiles[0].profile_id if profiles else None



        if not profile_id:

            return []



        cached = MarketingIntelligenceEngine.load_cached_anomalies(profile_id)

        return [{**a, "profile_id": profile_id} for a in cached]

