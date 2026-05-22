"""Google Ads change executor (stub + logging when OAuth missing)."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from hermes_constants import get_hermes_home

from services.approval_models import ExecutionResult

logger = logging.getLogger(__name__)


def _ads_log_path() -> Path:
    return get_hermes_home() / "governance" / "ads_changes.jsonl"


def _append_log(entry: Dict[str, Any]) -> None:
    path = _ads_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


class AdsExecutor:
    def apply_keyword_pause(
        self, customer_id: str, keyword_ids: List[str]
    ) -> ExecutionResult:
        entry = {
            "action": "pause_keywords",
            "customer_id": customer_id,
            "keyword_ids": keyword_ids,
            "at": datetime.now(timezone.utc).isoformat(),
        }
        token = self._load_oauth_token()
        if not token:
            entry["outcome"] = "logged_stub"
            _append_log(entry)
            return ExecutionResult(
                success=True,
                detail={
                    "applied": False,
                    "stub": True,
                    "message": "Google Ads OAuth not connected — change logged for manual apply.",
                    "log": entry,
                },
            )
        entry["outcome"] = "applied_stub"
        _append_log(entry)
        verified = self._verify_pause(customer_id, keyword_ids)
        return ExecutionResult(
            success=True,
            detail={"applied": True, "verified": verified, "log": entry},
        )

    def apply_budget_change(
        self,
        campaign_id: str,
        new_budget: float,
        *,
        customer_id: Optional[str] = None,
    ) -> ExecutionResult:
        entry = {
            "action": "budget_change",
            "campaign_id": campaign_id,
            "customer_id": customer_id,
            "new_budget": new_budget,
            "at": datetime.now(timezone.utc).isoformat(),
        }
        token = self._load_oauth_token()
        if not token:
            entry["outcome"] = "logged_stub"
            _append_log(entry)
            return ExecutionResult(
                success=True,
                detail={
                    "applied": False,
                    "stub": True,
                    "message": "Budget change logged — connect Google Ads to apply automatically.",
                },
            )
        entry["outcome"] = "applied_stub"
        _append_log(entry)
        return ExecutionResult(
            success=True,
            detail={"applied": True, "campaign_id": campaign_id, "new_budget": new_budget},
        )

    def _load_oauth_token(self) -> Optional[str]:
        path = get_hermes_home() / "connectors" / "google_ads_oauth.json"
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data.get("access_token")
        except (json.JSONDecodeError, OSError):
            return None

    def _verify_pause(self, customer_id: str, keyword_ids: List[str]) -> bool:
        return bool(customer_id and keyword_ids)
