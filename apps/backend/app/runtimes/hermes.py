"""OpenCore / Hermes engine runtime bridge."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.config import get_settings


@dataclass
class HermesRuntime:
    home: Path = field(default_factory=lambda: get_settings().home)
    profile: str = ""
    loaded: bool = False
    active_profile_id: Optional[str] = None
    employees_loaded: int = 0
    last_error: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.profile:
            self.profile = get_settings().hermes_profile

    def load_profile(self) -> bool:
        try:
            os.environ.setdefault("HERMES_HOME", str(self.home))
            os.environ.setdefault("LUMINARA_HOME", str(self.home))
            from hermes_constants import get_hermes_home

            self.home = get_hermes_home()
            self.loaded = True
            self.last_error = None

            employees_path = self.home / "employees.yaml"
            if employees_path.is_file():
                import yaml

                data = yaml.safe_load(employees_path.read_text(encoding="utf-8"))
                self.employees_loaded = len(data.get("employees", []) or [])
            else:
                self.employees_loaded = 0

            from services import business_dna_service as dna_svc

            profiles = dna_svc.list_profiles(home=self.home)
            if profiles:
                self.active_profile_id = profiles[0].profile_id
            return True
        except Exception as exc:
            self.loaded = False
            self.last_error = str(exc)
            return False

    async def delegate_employee(
        self, employee_name: str, task: str
    ) -> Dict[str, Any]:
        from agent.employees import EmployeeManager

        mgr = EmployeeManager(self.home)
        mgr.load_employees(install_template=False)
        return mgr.delegate_to(employee_name, task)

    def status_dict(self) -> Dict[str, Any]:
        return {
            "loaded": self.loaded,
            "home": str(self.home),
            "profile": self.profile,
            "active_profile_id": self.active_profile_id,
            "employees_loaded": self.employees_loaded,
            "error": self.last_error,
        }
