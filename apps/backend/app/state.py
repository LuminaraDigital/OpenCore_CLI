"""Process-wide runtime state (set during FastAPI lifespan)."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.runtimes.hermes import HermesRuntime
from app.runtimes.obliteratus import ObliteratusRuntime
from app.runtimes.ollama import OllamaRuntime
from app.runtimes.qdrant import QdrantRuntime


@dataclass
class AppState:
    ollama: OllamaRuntime = field(default_factory=OllamaRuntime)
    qdrant: QdrantRuntime = field(default_factory=QdrantRuntime)
    hermes: HermesRuntime = field(default_factory=HermesRuntime)
    obliteratus: ObliteratusRuntime | None = None
    scheduler_running: bool = False

    def __post_init__(self) -> None:
        if self.obliteratus is None:
            self.obliteratus = ObliteratusRuntime(self.ollama)


_app_state: AppState | None = None


def get_app_state() -> AppState:
    global _app_state
    if _app_state is None:
        _app_state = AppState()
    return _app_state


def set_app_state(state: AppState) -> None:
    global _app_state
    _app_state = state
