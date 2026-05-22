"""Port OpenCore / Hermes SKILL.md files into Claw Code `.claw/skills/` layout."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Optional

from hermes_constants import get_hermes_home

_REPO_ROOT = Path(__file__).resolve().parents[2]

# Phase 4 marketing skills → Claw skill filenames
DEFAULT_SKILL_SOURCES: Dict[str, str] = {
    "luminara-icp-research": "skills/marketing/icp-research/SKILL.md",
    "luminara-cold-email": "skills/marketing/cold-email-personaliser/SKILL.md",
    "luminara-weekly-intel": "skills/marketing/weekly-intel-report/SKILL.md",
    "luminara-lead-scorer": "skills/marketing/lead-scorer/SKILL.md",
}

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def _claw_home() -> Path:
    return get_hermes_home() / ".claw" / "skills"


def port_skill_to_claw(
    skill_path: Path,
    claw_name: Optional[str] = None,
    dest_dir: Optional[Path] = None,
) -> Path:
    """
    Read an OpenCore SKILL.md and write `.claw/skills/<name>.md` for Claw Code.
    """
    raw = skill_path.read_text(encoding="utf-8")
    body = raw
    front: Dict[str, str] = {}

    m = _FRONTMATTER_RE.match(raw)
    if m:
        front_block = m.group(1)
        body = raw[m.end() :]
        for line in front_block.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                front[k.strip()] = v.strip().strip('"')

    name = claw_name or front.get("name", skill_path.parent.name)
    if not name.startswith("luminara-"):
        name = f"luminara-{name.replace('_', '-')}"

    out_dir = dest_dir or _claw_home()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{name}.md"

    claw_front = "\n".join(
        [
            "---",
            f"name: {name}",
            f"description: {front.get('description', 'Luminara marketing skill.')}",
            "provider: luminara",
            f"source_skill: {skill_path.as_posix()}",
            "format: claw-v1",
            "---",
            "",
        ]
    )

    header = f"# {name.replace('-', ' ').title()}\n\n"
    note = (
        "> Ported from OpenCore CLI skill format for Claw Code execution.\n"
        "> Routed via local Ollama OpenAI-compatible endpoint.\n\n"
    )

    out_path.write_text(claw_front + header + note + body.lstrip(), encoding="utf-8")
    return out_path


def port_bundled_luminara_skills(repo_root: Optional[Path] = None) -> Dict[str, Path]:
    """Port all default Phase 4 marketing skills into ~/.luminara/.claw/skills/."""
    root = repo_root or _REPO_ROOT
    results: Dict[str, Path] = {}
    for claw_name, rel in DEFAULT_SKILL_SOURCES.items():
        src = root / rel
        if src.is_file():
            results[claw_name] = port_skill_to_claw(src, claw_name=claw_name)
    return results
