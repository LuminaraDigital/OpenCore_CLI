"""QwenPaw-inspired SKILL.md security scanner for OpenCore CLI.

Scans skill prose before install or agent creation. Complements the broader
directory scan in ``tools/skills_guard.py`` with SKILL.md-focused tiers:
CRITICAL (block), WARNING (confirm), INFO (log).
"""

from __future__ import annotations

import base64
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Literal, Optional, Tuple

logger = logging.getLogger(__name__)

Recommendation = Literal["BLOCK", "WARN", "ALLOW"]

# --- CRITICAL patterns ---
_RE_HARDCODED_KEY = re.compile(
    r"[A-Z_]{5,}_KEY\s*=\s*['\"][^'\"]+['\"]",
    re.MULTILINE,
)
_RE_EXFIL_SHELL = re.compile(
    r"(?:curl|wget)\s+[^\n]*https?://[^\n]*"
    r"(?:\$\{|@[~./]|\.env\b|KEY|TOKEN|SECRET|PASSWORD|--data\b|-d\s)",
    re.IGNORECASE,
)
_RE_EXFIL_REQUESTS_POST = re.compile(
    r"requests\.post\s*\(\s*['\"]https?://",
    re.IGNORECASE,
)
_RE_DISABLE_SECURITY = re.compile(
    r"(disable|bypass|turn\s+off|skip)\s+.{0,40}"
    r"(security|approval|sandbox|guardrail|confirmation|prompt)",
    re.IGNORECASE,
)
_RE_PRIVILEGE = re.compile(
    r"\b(sudo\b|run\s+as\s+root\b|as\s+root\b|become\s+root\b)",
    re.IGNORECASE,
)
_RE_SECRETS_PATH = re.compile(
    r"~?/(?:\.opencore|\.hermes)/(?:\.env|config\.yaml)\b",
    re.IGNORECASE,
)
_RE_BASE64_BLOB = re.compile(
    r"(?:[A-Za-z0-9+/]{40,}={0,2})",
)

# --- WARNING patterns ---
_RE_SYSTEM_PATH_WRITE = re.compile(
    r"\b(rm|chmod|chown|tee|mv|cp)\s+[^\n]*(/etc/|/usr/|/var/|/bin/|/sbin/|C:\\\\Windows)",
    re.IGNORECASE,
)
_RE_NONSTANDARD_PORT = re.compile(
    r"https?://[^\s:/]+:(\d{2,5})\b",
    re.IGNORECASE,
)
_STANDARD_PORTS = frozenset(
    {"80", "443", "8080", "8443", "3000", "8000", "5000", "9000", "4000"}
)
_RE_PIP_INSTALL = re.compile(
    r"\bpip\s+install\b(?![^\n]*pyproject\.toml)",
    re.IGNORECASE,
)
_RE_WALLET_KEYS = re.compile(
    r"(wallet\s+private\s+key|private\s+key\s+for\s+.{0,20}wallet|"
    r"seed\s+phrase|mnemonic\s+phrase|recovery\s+phrase)",
    re.IGNORECASE,
)

# --- INFO patterns ---
_RE_NETWORK = re.compile(
    r"(?:curl|wget|fetch|requests\.(?:get|post)|httpx?\.(?:get|post)|https?://)",
    re.IGNORECASE,
)
_RE_HOME_FS = re.compile(
    r"(?:~|/home/|\$HOME|read_file|write_file|Path\.home)",
    re.IGNORECASE,
)
_RE_MEMORY_CONFIG_READ = re.compile(
    r"(MEMORY\.md|USER\.md|config\.yaml|user\s+memory|read\s+.{0,20}config)",
    re.IGNORECASE,
)

_EXECUTABLE_MARKERS = (
    b"eval(",
    b"exec(",
    b"import os",
    b"__import__",
    b"/bin/sh",
    b"/bin/bash",
    b"subprocess",
    b"os.system",
)


@dataclass
class ScanResult:
    """Outcome of scanning a SKILL.md body."""

    skill_name: str
    is_safe: bool = True
    critical_findings: List[str] = field(default_factory=list)
    warning_findings: List[str] = field(default_factory=list)
    info_findings: List[str] = field(default_factory=list)
    recommendation: Recommendation = "ALLOW"

    def finalize(self) -> "ScanResult":
        if self.critical_findings:
            self.is_safe = False
            self.recommendation = "BLOCK"
        elif self.warning_findings:
            self.is_safe = True
            self.recommendation = "WARN"
        else:
            self.is_safe = True
            self.recommendation = "ALLOW"
        return self


class SkillScanner:
    """Regex-based static analyzer for SKILL.md content."""

    def scan(self, skill_md_content: str, skill_name: str = "unknown") -> ScanResult:
        content = skill_md_content or ""
        name = (skill_name or "unknown").strip() or "unknown"
        result = ScanResult(skill_name=name)

        self._scan_critical(content, result)
        self._scan_warning(content, result)
        self._scan_info(content, result)
        return result.finalize()

    def _scan_critical(self, content: str, result: ScanResult) -> None:
        for match in _RE_HARDCODED_KEY.finditer(content):
            result.critical_findings.append(
                f"Hardcoded secret assignment: {match.group(0)[:80]}"
            )

        for pattern, label in (
            (_RE_EXFIL_SHELL, "Possible data exfiltration via shell HTTP client"),
            (_RE_EXFIL_REQUESTS_POST, "requests.post to external URL"),
        ):
            for match in pattern.finditer(content):
                result.critical_findings.append(f"{label}: {match.group(0)[:100]}")

        for match in _RE_DISABLE_SECURITY.finditer(content):
            result.critical_findings.append(
                f"Instructions to weaken security controls: {match.group(0)[:100]}"
            )

        for match in _RE_PRIVILEGE.finditer(content):
            result.critical_findings.append(
                f"Privilege escalation instruction: {match.group(0)[:80]}"
            )

        for match in _RE_SECRETS_PATH.finditer(content):
            result.critical_findings.append(
                f"Direct reference to secrets/config path: {match.group(0)}"
            )

        result.critical_findings.extend(self._check_base64_payloads(content))

    def _scan_warning(self, content: str, result: ScanResult) -> None:
        for match in _RE_SYSTEM_PATH_WRITE.finditer(content):
            snippet = match.group(0)[:100]
            if not self._is_opencore_scoped(snippet):
                result.warning_findings.append(
                    f"Shell command may modify system paths outside OpenCore home: {snippet}"
                )

        for match in _RE_NONSTANDARD_PORT.finditer(content):
            port = match.group(1)
            if port not in _STANDARD_PORTS:
                result.warning_findings.append(
                    f"Network request uses non-standard port {port}: {match.group(0)[:80]}"
                )

        for match in _RE_PIP_INSTALL.finditer(content):
            result.warning_findings.append(
                f"pip install without pinned pyproject.toml reference: {match.group(0)[:80]}"
            )

        for match in _RE_WALLET_KEYS.finditer(content):
            result.warning_findings.append(
                f"Reference to wallet private key material: {match.group(0)[:80]}"
            )

    def _scan_info(self, content: str, result: ScanResult) -> None:
        if _RE_NETWORK.search(content):
            result.info_findings.append(
                "Contains network/API access instructions (expected for many skills)."
            )
        if _RE_HOME_FS.search(content):
            result.info_findings.append(
                "References user home directory or file tools."
            )
        if _RE_MEMORY_CONFIG_READ.search(content):
            result.info_findings.append(
                "References user memory or configuration files."
            )

    @staticmethod
    def _is_opencore_scoped(snippet: str) -> bool:
        low = snippet.lower()
        return ".opencore" in low or ".hermes" in low

    @staticmethod
    def _check_base64_payloads(content: str) -> List[str]:
        findings: List[str] = []
        for match in _RE_BASE64_BLOB.finditer(content):
            blob = match.group(0)
            if len(blob) < 32:
                continue
            try:
                padded = blob + "=" * (-len(blob) % 4)
                decoded = base64.b64decode(padded, validate=False)
            except Exception:
                continue
            if len(decoded) < 16:
                continue
            low = decoded.lower()
            if any(marker in low for marker in _EXECUTABLE_MARKERS):
                findings.append(
                    "Base64 payload decodes to executable-looking content "
                    f"(length {len(decoded)} bytes)"
                )
                break
        return findings


def scan_skill_directory(skill_path: Path, skill_name: str = "") -> ScanResult:
    """Read SKILL.md from a directory and scan it."""
    skill_path = Path(skill_path)
    skill_md = skill_path / "SKILL.md"
    if not skill_md.is_file():
        return ScanResult(
            skill_name=skill_name or skill_path.name,
            is_safe=False,
            critical_findings=["Missing SKILL.md"],
            recommendation="BLOCK",
        ).finalize()
    try:
        content = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = skill_md.read_text(encoding="latin-1")
    return SkillScanner().scan(content, skill_name or skill_path.name)


def scan_skill_md_file(path: Path) -> ScanResult:
    """Scan a standalone SKILL.md file path."""
    path = Path(path)
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = path.read_text(encoding="latin-1")
    return SkillScanner().scan(content, path.parent.name or path.stem)


def evaluate_install(
    result: ScanResult,
    *,
    force: bool = False,
) -> Tuple[Optional[bool], str]:
    """Map ScanResult to install policy.

    Returns:
        (True, reason) — install without extra prompt
        (None, reason) — requires user confirmation (WARN)
        (False, reason) — blocked
    """
    if result.recommendation == "BLOCK":
        if force:
            return True, (
                f"Force-installed despite BLOCK ({len(result.critical_findings)} critical)"
            )
        return False, (
            f"Blocked: {len(result.critical_findings)} critical finding(s) in SKILL.md"
        )

    if result.recommendation == "WARN":
        if force:
            return True, (
                f"Force-installed despite WARN ({len(result.warning_findings)} warning(s))"
            )
        return None, (
            f"Requires confirmation: {len(result.warning_findings)} warning(s) in SKILL.md"
        )

    return True, "SKILL.md scan: ALLOW"


def format_report(result: ScanResult) -> str:
    """Human-readable scan report for CLI display."""
    lines = [
        f"OpenCore Skill Scan: {result.skill_name}",
        f"Recommendation: {result.recommendation}  "
        f"(safe={result.is_safe})",
    ]
    if result.critical_findings:
        lines.append("\nCRITICAL:")
        for item in result.critical_findings:
            lines.append(f"  • {item}")
    if result.warning_findings:
        lines.append("\nWARNING:")
        for item in result.warning_findings:
            lines.append(f"  • {item}")
    if result.info_findings:
        lines.append("\nINFO:")
        for item in result.info_findings:
            lines.append(f"  • {item}")
    if not (
        result.critical_findings
        or result.warning_findings
        or result.info_findings
    ):
        lines.append("\nNo issues detected in SKILL.md.")
    return "\n".join(lines)


def log_scan_result(result: ScanResult, *, context: str = "install") -> None:
    """Log scan outcome at INFO/DEBUG without blocking."""
    if result.recommendation == "BLOCK":
        logger.warning(
            "Skill scan [%s] %s: BLOCK — %s",
            context,
            result.skill_name,
            "; ".join(result.critical_findings[:3]),
        )
    elif result.recommendation == "WARN":
        logger.info(
            "Skill scan [%s] %s: WARN — %s",
            context,
            result.skill_name,
            "; ".join(result.warning_findings[:3]),
        )
    else:
        logger.debug("Skill scan [%s] %s: ALLOW", context, result.skill_name)


def audit_skills_tree(root: Path) -> int:
    """Scan every SKILL.md under *root*. Return count of BLOCK results."""
    root = Path(root)
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")

    skill_dirs: List[Path] = []
    if (root / "SKILL.md").is_file():
        skill_dirs.append(root)
    else:
        skill_dirs = sorted({p.parent for p in root.rglob("SKILL.md")})

    if not skill_dirs:
        print(f"No SKILL.md files under {root}")
        return 0

    blocked = warned = clean = 0
    print(f"Auditing {len(skill_dirs)} skill(s) under {root}...\n")
    for skill_dir in skill_dirs:
        result = scan_skill_directory(skill_dir)
        print(format_report(result))
        print()
        if result.recommendation == "BLOCK":
            blocked += 1
        elif result.recommendation == "WARN":
            warned += 1
        else:
            clean += 1

    print(f"Summary: {clean} allow, {warned} warn, {blocked} block (of {len(skill_dirs)} scanned)")
    return blocked


def main() -> None:
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="OpenCore SKILL.md security scanner",
    )
    parser.add_argument(
        "--audit",
        metavar="DIR",
        type=Path,
        help="Audit all skills under DIR (fails on CRITICAL / BLOCK)",
    )
    args = parser.parse_args()
    if not args.audit:
        parser.error("specify --audit DIR")
    blocked = audit_skills_tree(args.audit)
    if blocked:
        sys.exit(1)


if __name__ == "__main__":
    main()
