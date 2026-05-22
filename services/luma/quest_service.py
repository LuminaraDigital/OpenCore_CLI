"""LUMA quests — milestones that drive client engagement."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class QuestDefinition:
    key: str
    title: str
    description: str
    target: int
    reward: int
    category: str  # quick | weekly | big


QUEST_CATALOG: List[QuestDefinition] = [
    QuestDefinition(
        "complete_dna",
        "Complete your Business Profile",
        "Tell us about your business so your AI team can personalise everything.",
        1,
        100,
        "quick",
    ),
    QuestDefinition(
        "connect_ga4",
        "Connect Google Analytics",
        "Link GA4 so we can spot traffic changes automatically.",
        1,
        75,
        "quick",
    ),
    QuestDefinition(
        "weekly_report",
        "Run your weekly intelligence report",
        "See what changed in your marketing this week.",
        1,
        120,
        "weekly",
    ),
    QuestDefinition(
        "approve_emails",
        "Approve 3 email drafts",
        "Review and send outreach your team prepared.",
        3,
        150,
        "weekly",
    ),
    QuestDefinition(
        "book_meeting",
        "Book a meeting from a Luminara lead",
        "Turn research into a real sales conversation.",
        1,
        500,
        "big",
    ),
    QuestDefinition(
        "refer_business",
        "Refer another business",
        "Introduce a peer who would benefit from Luminara.",
        1,
        800,
        "big",
    ),
]


def quest_definitions() -> List[Dict[str, Any]]:
    return [
        {
            "key": q.key,
            "title": q.title,
            "description": q.description,
            "target": q.target,
            "reward": q.reward,
            "category": q.category,
        }
        for q in QUEST_CATALOG
    ]


def definition_for(key: str) -> Optional[QuestDefinition]:
    for q in QUEST_CATALOG:
        if q.key == key:
            return q
    return None


class QuestService:
    """Merges catalog with per-profile progress rows."""

    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def list_quests(self, profile_id: str) -> List[Dict[str, Any]]:
        progress = self._load_progress(profile_id)
        out: List[Dict[str, Any]] = []
        for q in QUEST_CATALOG:
            row = progress.get(q.key, {})
            current = int(row.get("progress", 0))
            status = row.get("status") or ("completed" if current >= q.target else "active")
            out.append(
                {
                    "key": q.key,
                    "title": q.title,
                    "description": q.description,
                    "target": q.target,
                    "reward": q.reward,
                    "category": q.category,
                    "progress": min(current, q.target),
                    "status": status,
                }
            )
        return out

    def advance(self, profile_id: str, quest_key: str, amount: int = 1) -> Dict[str, Any]:
        q = definition_for(quest_key)
        if not q:
            return {"success": False, "error": "unknown_quest"}
        progress = self._load_progress(profile_id)
        row = progress.get(quest_key, {"progress": 0, "status": "active"})
        if row.get("status") == "completed":
            return {"success": True, "already_completed": True, "quest_key": quest_key}
        row["progress"] = int(row.get("progress", 0)) + amount
        if row["progress"] >= q.target:
            row["status"] = "completed"
            from services.luma.luma_store import LumaStore

            store = LumaStore(self._db)
            store.add_credits(
                profile_id,
                q.reward,
                f"quest:{quest_key}",
                metadata={"quest": quest_key},
            )
        progress[quest_key] = row
        self._save_progress(profile_id, progress)
        return {
            "success": True,
            "quest_key": quest_key,
            "progress": row["progress"],
            "status": row["status"],
            "reward_awarded": q.reward if row["status"] == "completed" else 0,
        }

    def _load_progress(self, profile_id: str) -> Dict[str, Any]:
        if self._db is None:
            return {}
        from app.db.models import LumaQuestProgress

        rows = (
            self._db.query(LumaQuestProgress)
            .filter(LumaQuestProgress.profile_id == profile_id)
            .all()
        )
        return {
            r.quest_key: {"progress": r.progress, "status": r.status}
            for r in rows
        }

    def _save_progress(self, profile_id: str, progress: Dict[str, Any]) -> None:
        if self._db is None:
            return
        from app.db.models import LumaQuestProgress

        for key, row in progress.items():
            existing = (
                self._db.query(LumaQuestProgress)
                .filter(
                    LumaQuestProgress.profile_id == profile_id,
                    LumaQuestProgress.quest_key == key,
                )
                .first()
            )
            if existing:
                existing.progress = int(row.get("progress", 0))
                existing.status = str(row.get("status", "active"))
            else:
                self._db.add(
                    LumaQuestProgress(
                        id=f"{profile_id}:{key}",
                        profile_id=profile_id,
                        quest_key=key,
                        progress=int(row.get("progress", 0)),
                        status=str(row.get("status", "active")),
                    )
                )
        self._db.commit()
