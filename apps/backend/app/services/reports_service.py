"""Report generation and export."""



from __future__ import annotations



from typing import Any, Dict, List, Optional



from sqlalchemy.orm import Session



from app.db import repositories as repo

from app.db.models import Report





class ReportsService:

    def __init__(self, db: Session) -> None:

        self.db = db



    def generate_weekly(self, profile_id: str) -> Report:

        from services.marketing_intelligence import MarketingIntelligenceEngine



        from services.luminara_honest import use_demo_fixtures

        engine = MarketingIntelligenceEngine(demo_mode=use_demo_fixtures())

        weekly = engine.run_weekly_analysis(profile_id)



        report = repo.save_report(

            self.db,

            profile_id=profile_id,

            content_md=weekly.markdown,

            report_type="weekly_intel",

        )



        for action in weekly.actions:

            repo.add_action_item(

                self.db,

                profile_id=profile_id,

                type=action.type.lower(),

                title=action.title,

                description=action.description,

                impact_score=action.priority_score,

            )

        return report



    def export_report(self, report_id: str, fmt: str = "markdown") -> Dict[str, Any]:

        row = repo.get_report(self.db, report_id)

        if not row:

            raise ValueError(f"Report not found: {report_id}")

        if fmt == "pdf":

            return {

                "format": "pdf",

                "note": "PDF export stub — returns markdown bytes for now",

                "content": row.content_md,

            }

        return {"format": "markdown", "content": row.content_md}


