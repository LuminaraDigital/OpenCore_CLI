"""User YAML sequence files — portable cold-email sequences on disk."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from hermes_constants import get_hermes_home

from services.lead_gen.industry_templates import IndustrySequenceTemplate, SequenceStepTemplate
from services.lead_gen.template_placeholders import render_with_placeholders

_REPO_SEQUENCES = Path(__file__).resolve().parent.parent.parent / "sequences"


def sequence_dirs() -> List[Path]:
    home = get_hermes_home() / "sequences"
    home.mkdir(parents=True, exist_ok=True)
    dirs = [home]
    if _REPO_SEQUENCES.is_dir():
        dirs.append(_REPO_SEQUENCES)
    return dirs


def _load_yaml_file(path: Path) -> Optional[Dict[str, Any]]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    return data if isinstance(data, dict) else None


def discover_yaml_sequences() -> Dict[str, Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    for root in sequence_dirs():
        for path in sorted(root.glob("*.yaml")) + sorted(root.glob("*.yml")):
            data = _load_yaml_file(path)
            if not data:
                continue
            sid = str(data.get("id") or path.stem).strip().lower()
            if not sid or sid in found:
                continue
            data["_path"] = str(path)
            data["_source"] = "yaml"
            found[sid] = data
    return found


def list_yaml_templates() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for sid, data in discover_yaml_sequences().items():
        follow = data.get("follow_ups") or []
        warm = data.get("warm_follow_ups") or []
        out.append(
            {
                "id": sid,
                "name": data.get("name") or sid,
                "industry_tags": data.get("industry_tags") or [],
                "description": data.get("description") or "",
                "steps": 1 + len(follow),
                "warm_steps": len(warm),
                "source": "yaml",
                "path": data.get("_path"),
            }
        )
    return sorted(out, key=lambda x: x["id"])


def get_yaml_template(template_id: str) -> Dict[str, Any]:
    key = template_id.lower().strip()
    if not key.startswith("yaml:"):
        key = key
    bare = key.replace("yaml:", "", 1)
    all_seq = discover_yaml_sequences()
    if bare not in all_seq:
        raise ValueError(f"Unknown YAML sequence: {template_id}")
    return all_seq[bare]


def yaml_to_industry_template(data: Dict[str, Any]) -> IndustrySequenceTemplate:
    sid = str(data.get("id") or "custom")

    def _steps(raw: Any) -> List[SequenceStepTemplate]:
        items: List[SequenceStepTemplate] = []
        for row in raw or []:
            if not isinstance(row, dict):
                continue
            items.append(
                SequenceStepTemplate(
                    int(row.get("day_offset") or row.get("day") or 3),
                    str(row.get("angle") or "follow_up"),
                    str(row.get("subject") or row.get("subject_template") or ""),
                    str(row.get("body") or row.get("body_template") or ""),
                )
            )
        return items

    subjects = data.get("initial_subjects") or data.get("subjects") or []
    if isinstance(subjects, str):
        subjects = [subjects]
    return IndustrySequenceTemplate(
        id=sid,
        name=str(data.get("name") or sid),
        industry_tags=list(data.get("industry_tags") or []),
        description=str(data.get("description") or ""),
        initial_subject_templates=[str(s) for s in subjects if s],
        follow_ups=_steps(data.get("follow_ups")),
        warm_follow_ups=_steps(data.get("warm_follow_ups")),
    )


def yaml_meta_overrides(template_id: str) -> Dict[str, Any]:
    """Per-sequence YAML knobs merged into lead meta on apply."""
    data = get_yaml_template(template_id)
    out: Dict[str, Any] = {}
    for key in ("send_days", "send_window_start", "send_window_end", "stop_on_domain_reply"):
        if data.get(key) is not None:
            out[key] = data[key]
    return out
