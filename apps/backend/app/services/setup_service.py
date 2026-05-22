"""First-run setup and bootstrap."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from app.config import get_settings
from app.state import get_app_state


class SetupService:
    CHECKS = (
        "home_directory",
        "sqlite_database",
        "business_dna_dir",
        "employees_yaml",
        "ollama",
        "qdrant",
        "hermes_profile",
        "first_business_profile",
    )

    def bootstrap(self, *, force: bool = False) -> Dict[str, Any]:
        settings = get_settings()
        home = settings.home
        created: list[str] = []

        for sub in (
            "business_dna",
            "agents",
            "logs",
            "desktop",
            "connectors",
            "skills",
        ):
            path = home / sub
            if force or not path.exists():
                path.mkdir(parents=True, exist_ok=True)
                if sub not in created:
                    created.append(sub)

        db_path = Path(settings.database_url.replace("sqlite:///", ""))
        db_path.parent.mkdir(parents=True, exist_ok=True)

        repo_root = Path(__file__).resolve().parents[4]
        employees_example = repo_root / "employees.yaml.example"
        employees_path = home / "employees.yaml"
        if not employees_path.exists() and employees_example.is_file():
            employees_path.write_text(
                employees_example.read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            created.append("employees.yaml")

        return {
            "success": True,
            "home": str(home),
            "created": created,
            "completion_percent": self.status()["completion_percent"],
        }

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        home = settings.home
        state = get_app_state()
        checks: Dict[str, bool] = {}

        checks["home_directory"] = home.is_dir()
        checks["sqlite_database"] = "sqlite" in settings.database_url
        checks["business_dna_dir"] = (home / "business_dna").is_dir()
        checks["employees_yaml"] = (home / "employees.yaml").is_file()

        checks["ollama"] = state.ollama.reachable
        checks["qdrant"] = state.qdrant.reachable
        checks["hermes_profile"] = state.hermes.loaded

        try:
            from services import business_dna_service as dna_svc

            checks["first_business_profile"] = len(dna_svc.list_profiles(home=home)) > 0
        except Exception:
            checks["first_business_profile"] = False

        done = sum(1 for v in checks.values() if v)
        total = len(checks)
        percent = int(round(100 * done / total)) if total else 0

        return {
            "completion_percent": percent,
            "checks": checks,
            "home": str(home),
        }
