"""Local Ghost registry under Luminara home (not Ghost's ~/.config/ghost)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _registry_path(home: Path) -> Path:
    return home / "ghost_registry.json"


@dataclass
class ForkRecord:
    name: str
    source: str
    created_at: str


@dataclass
class GhostRegistry:
    main_database: str = "luminara-main"
    last_fork: Optional[str] = None
    forks: List[ForkRecord] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "main_database": self.main_database,
            "last_fork": self.last_fork,
            "forks": [asdict(f) for f in self.forks],
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GhostRegistry":
        forks_raw = data.get("forks") or []
        forks = []
        for item in forks_raw:
            if isinstance(item, dict) and item.get("name"):
                forks.append(
                    ForkRecord(
                        name=str(item["name"]),
                        source=str(item.get("source") or ""),
                        created_at=str(item.get("created_at") or ""),
                    )
                )
        return cls(
            main_database=str(data.get("main_database") or "luminara-main"),
            last_fork=data.get("last_fork"),
            forks=forks,
            notes=str(data.get("notes") or ""),
        )

    def record_fork(self, name: str, source: str) -> None:
        rec = ForkRecord(
            name=name,
            source=source,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self.forks = [f for f in self.forks if f.name != name][:19]
        self.forks.insert(0, rec)
        self.last_fork = name


def load_registry(home: Path) -> GhostRegistry:
    path = _registry_path(home)
    if not path.is_file():
        return GhostRegistry()
    try:
        return GhostRegistry.from_dict(json.loads(path.read_text(encoding="utf-8")))
    except Exception:
        return GhostRegistry()


def save_registry(home: Path, registry: GhostRegistry) -> Path:
    path = _registry_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(registry.to_dict(), indent=2), encoding="utf-8")
    return path
