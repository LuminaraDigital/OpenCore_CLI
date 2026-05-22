"""LUMA credit balance, ledger, tiers, and redemptions."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

TIER_THRESHOLDS = [
    ("bronze", 0),
    ("silver", 500),
    ("gold", 2000),
    ("platinum", 5000),
    ("diamond", 12000),
]

REWARD_CATALOG = [
    {
        "key": "priority_support",
        "name": "Priority support week",
        "description": "Jump the queue for human review on approvals.",
        "cost": 400,
        "icon": "⚡",
    },
    {
        "key": "extra_leads",
        "name": "10 bonus lead researches",
        "description": "Your team researches ten extra high-fit prospects.",
        "cost": 600,
        "icon": "🎯",
    },
    {
        "key": "strategy_call",
        "name": "30-min strategy call",
        "description": "Live session with a Luminara growth strategist.",
        "cost": 1200,
        "icon": "📞",
    },
    {
        "key": "founding_badge",
        "name": "Founding client badge",
        "description": "Permanent recognition on your portal and reports.",
        "cost": 2500,
        "icon": "★",
    },
]


def tier_for_balance(balance: int) -> str:
    current = "bronze"
    for name, threshold in TIER_THRESHOLDS:
        if balance >= threshold:
            current = name
    return current


def next_tier_info(balance: int) -> Dict[str, Any]:
    tier = tier_for_balance(balance)
    idx = next(i for i, (n, _) in enumerate(TIER_THRESHOLDS) if n == tier)
    if idx + 1 >= len(TIER_THRESHOLDS):
        return {"tier": tier, "next_tier": None, "credits_to_next": 0}
    next_name, next_threshold = TIER_THRESHOLDS[idx + 1]
    return {
        "tier": tier,
        "next_tier": next_name,
        "credits_to_next": max(0, next_threshold - balance),
        "next_threshold": next_threshold,
    }


class LumaStore:
    def __init__(self, db_session=None) -> None:
        self._db = db_session

    def get_balance(self, profile_id: str) -> Dict[str, Any]:
        row = self._get_or_create_balance(profile_id)
        info = next_tier_info(row.balance)
        return {
            "profile_id": profile_id,
            "balance": row.balance,
            "tier": row.tier or info["tier"],
            **info,
        }

    def add_credits(
        self,
        profile_id: str,
        amount: int,
        action: str,
        *,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if amount == 0:
            return self.get_balance(profile_id)
        row = self._get_or_create_balance(profile_id)
        row.balance = max(0, row.balance + amount)
        row.tier = tier_for_balance(row.balance)
        row.updated_at = datetime.now(timezone.utc)
        entry = self._append_ledger(
            profile_id,
            action,
            amount,
            row.balance,
            metadata=metadata,
        )
        self._db.commit()
        return {"balance": row.balance, "tier": row.tier, "entry": entry}

    def spend_credits(
        self,
        profile_id: str,
        amount: int,
        action: str,
        *,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        row = self._get_or_create_balance(profile_id)
        if row.balance < amount:
            return {"success": False, "error": "insufficient_balance", "balance": row.balance}
        row.balance -= amount
        row.tier = tier_for_balance(row.balance)
        row.updated_at = datetime.now(timezone.utc)
        entry = self._append_ledger(
            profile_id,
            action,
            -amount,
            row.balance,
            metadata=metadata,
        )
        self._db.commit()
        return {"success": True, "balance": row.balance, "tier": row.tier, "entry": entry}

    def list_ledger(
        self,
        profile_id: str,
        *,
        limit: int = 50,
        kind: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        from app.db.models import LumaLedgerRow

        q = (
            self._db.query(LumaLedgerRow)
            .filter(LumaLedgerRow.profile_id == profile_id)
            .order_by(LumaLedgerRow.created_at.desc())
        )
        if kind == "earned":
            q = q.filter(LumaLedgerRow.credits_delta > 0)
        elif kind == "spent":
            q = q.filter(LumaLedgerRow.credits_delta < 0)
        elif kind == "quest":
            q = q.filter(LumaLedgerRow.action.like("quest:%"))
        rows = q.limit(limit).all()
        return [self._ledger_to_dict(r) for r in rows]

    def list_rewards(self, profile_id: str) -> List[Dict[str, Any]]:
        bal = self.get_balance(profile_id)["balance"]
        out = []
        for r in REWARD_CATALOG:
            out.append(
                {
                    **r,
                    "unlocked": bal >= r["cost"],
                    "credits_needed": max(0, r["cost"] - bal),
                }
            )
        return out

    def redeem(self, profile_id: str, reward_key: str) -> Dict[str, Any]:
        reward = next((r for r in REWARD_CATALOG if r["key"] == reward_key), None)
        if not reward:
            return {"success": False, "error": "unknown_reward"}
        spend = self.spend_credits(
            profile_id,
            reward["cost"],
            f"redeem:{reward_key}",
            metadata={"reward": reward_key},
        )
        if not spend.get("success"):
            return spend
        from app.db.models import LumaRedemption

        red = LumaRedemption(
            id=str(uuid.uuid4()),
            profile_id=profile_id,
            reward_key=reward_key,
            cost=reward["cost"],
            status="pending",
            created_at=datetime.now(timezone.utc),
        )
        self._db.add(red)
        self._db.commit()
        return {
            "success": True,
            "redemption_id": red.id,
            "reward": reward,
            "balance": spend["balance"],
        }

    def seed_demo_progress(self, profile_id: str) -> None:
        """Demo profile: partial quest progress + starter balance."""
        row = self._get_or_create_balance(profile_id)
        if row.balance < 100:
            row.balance = 1840
            row.tier = tier_for_balance(row.balance)
        from app.db.models import LumaQuestProgress

        demos = {
            "complete_dna": (1, "completed"),
            "connect_ga4": (1, "completed"),
            "weekly_report": (1, "completed"),
            "approve_emails": (2, "active"),
            "book_meeting": (0, "active"),
        }
        for key, (prog, status) in demos.items():
            existing = (
                self._db.query(LumaQuestProgress)
                .filter(
                    LumaQuestProgress.profile_id == profile_id,
                    LumaQuestProgress.quest_key == key,
                )
                .first()
            )
            if not existing:
                self._db.add(
                    LumaQuestProgress(
                        id=f"{profile_id}:{key}",
                        profile_id=profile_id,
                        quest_key=key,
                        progress=prog,
                        status=status,
                    )
                )
        self._db.commit()

    def _get_or_create_balance(self, profile_id: str):
        from app.db.models import LumaBalance

        row = (
            self._db.query(LumaBalance)
            .filter(LumaBalance.profile_id == profile_id)
            .first()
        )
        if row:
            return row
        row = LumaBalance(
            profile_id=profile_id,
            balance=0,
            tier="bronze",
            updated_at=datetime.now(timezone.utc),
        )
        self._db.add(row)
        self._db.flush()
        return row

    def _append_ledger(
        self,
        profile_id: str,
        action: str,
        credits_delta: int,
        balance_after: int,
        *,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        from app.db.models import LumaLedgerRow

        row = LumaLedgerRow(
            id=str(uuid.uuid4()),
            profile_id=profile_id,
            action=action,
            credits_delta=credits_delta,
            balance_after=balance_after,
            metadata_json=json.dumps(metadata or {}),
            created_at=datetime.now(timezone.utc),
        )
        self._db.add(row)
        return self._ledger_to_dict(row)

    @staticmethod
    def _ledger_to_dict(row) -> Dict[str, Any]:
        try:
            meta = json.loads(row.metadata_json or "{}")
        except json.JSONDecodeError:
            meta = {}
        return {
            "id": row.id,
            "profile_id": row.profile_id,
            "action": row.action,
            "credits_delta": row.credits_delta,
            "balance_after": row.balance_after,
            "metadata": meta,
            "created_at": row.created_at.isoformat() if row.created_at else "",
        }
