"""Run OpenCore/Hermes AIAgent for Luminara desktop chat (tools + web search)."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from app.config import get_luminara_home

logger = logging.getLogger(__name__)

COPILOT_TOOLSETS = ("web", "browser", "search", "file", "terminal")

# Smaller models first — large models (qwen3.6) often exceed available RAM on desktop.
OLLAMA_TOOL_MODEL_CANDIDATES = (
    "wesjos/Qwen3-4B-toolcall:q4_k_m",
    "qwen3:8b",
    "hermes3:latest",
    "aleshribar3/deepseek-r1-tool-calling:latest",
    "qwen3-agent:latest",
    "qwen3.6:latest",
)

_MEMORY_ERROR_MARKERS = (
    "requires more system memory",
    "out of memory",
    "oom",
    "insufficient memory",
)

COPILOT_SYSTEM_PROMPT = """You are Luminara, a marketing operations assistant in the desktop app.

## Tool policy (mandatory)
Before answering anything that needs current or external facts, call the right tool:
| Need | Tool |
|------|------|
| Find businesses, leads, rankings, news | `web_search` |
| Read a specific page / site content | `web_extract` |
| Interactive pages, forms, JS-heavy sites | `browser_navigate` then `browser_snapshot` |
| Local files | `read_file` / `search_files` |

Luminara may auto-run `web_search` before you reply — those results are in the system context.
Still call `web_extract` or browser tools when you need emails, phone numbers, or page detail.

Never answer "I don't have access" or "I cannot search the web" — use tools or the auto-run results.
Never invent emails, phone numbers, or ad-spend data; only cite tool output."""


def copilot_agent_enabled() -> bool:
    if os.environ.get("LUMINARA_COPILOT_USE_AGENT", "1").lower() in (
        "0",
        "false",
        "no",
    ):
        return False
    if web_tools_configured():
        return True
    # Local Ollama with a tool-capable model — no cloud search keys required.
    from services.ollama_endpoint import get_configured_ollama_base

    return _pick_ollama_tool_model(get_configured_ollama_base()) is not None


def web_tools_configured() -> bool:
    return any(
        os.environ.get(key, "").strip()
        for key in (
            "TAVILY_API_KEY",
            "FIRECRAWL_API_KEY",
            "EXA_API_KEY",
            "PARALLEL_API_KEY",
            "SEARXNG_URL",
        )
    )


def _reload_env_from_home() -> None:
    """Merge ~/.luminara/.env into os.environ (backend may have started before keys were saved)."""
    env_path = get_luminara_home() / ".env"
    if not env_path.is_file():
        return
    try:
        for line in env_path.read_text(encoding="utf-8").splitlines():
            t = line.strip()
            if not t or t.startswith("#") or "=" not in t:
                continue
            key, _, val = t.partition("=")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and val:
                os.environ[key] = val
    except OSError as exc:
        logger.debug("Could not read %s: %s", env_path, exc)


def _bootstrap_hermes_home() -> None:
    _reload_env_from_home()
    home = str(get_luminara_home())
    os.environ["HERMES_HOME"] = home
    os.environ["LUMINARA_HOME"] = home
    os.environ.setdefault("HERMES_YOLO_MODE", "1")
    os.environ.setdefault("HERMES_ACCEPT_HOOKS", "1")

    # Register Tavily / Firecrawl / Exa web provider plugins (required for web_search).
    try:
        from hermes_cli.plugins import discover_plugins

        discover_plugins()
    except Exception as exc:
        logger.warning("Plugin discovery failed: %s", exc)


def _ensure_copilot_config() -> None:
    """Ensure web backends + optional context override exist in config.yaml."""
    home = get_luminara_home()
    path = home / "config.yaml"
    try:
        import yaml
    except ImportError:
        return

    data: Dict[str, Any] = {}
    if path.is_file():
        try:
            loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}

    web = data.setdefault("web", {})
    if os.environ.get("TAVILY_API_KEY", "").strip():
        web.setdefault("search_backend", "tavily")
    if os.environ.get("FIRECRAWL_API_KEY", "").strip():
        web.setdefault("extract_backend", "firecrawl")
        web.setdefault("backend", "firecrawl")

    model = data.setdefault("model", {})
    if isinstance(model, dict):
        # Local Ollama models often report <64K; Hermes requires 64K for tool loops.
        model.setdefault("context_length", 65536)

    aux = data.setdefault("auxiliary", {})
    if isinstance(aux, dict):
        comp = aux.setdefault("compression", {})
        if isinstance(comp, dict):
            comp.setdefault("enabled", False)
            comp.setdefault("context_length", 65536)

    if web != data.get("web") or "model" in data:
        try:
            home.mkdir(parents=True, exist_ok=True)
            path.write_text(yaml.safe_dump(data, default_flow_style=False), encoding="utf-8")
        except OSError as exc:
            logger.debug("Could not write %s: %s", path, exc)


def _ollama_installed_models(base_url: str) -> List[str]:
    try:
        r = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=5.0)
        r.raise_for_status()
        return [
            m.get("name", "")
            for m in r.json().get("models", [])
            if m.get("name")
        ]
    except Exception as exc:
        logger.debug("Ollama model list failed: %s", exc)
        return []


def _match_installed_model(candidate: str, installed: List[str]) -> Optional[str]:
    for name in installed:
        if name == candidate or name.startswith(f"{candidate}:"):
            return name
    return None


def _list_ollama_tool_models(base_url: str) -> List[str]:
    """Installed models in preference order (small / tool-capable first)."""
    installed = _ollama_installed_models(base_url)
    if not installed:
        return []
    explicit = os.environ.get("LUMINARA_COPILOT_OLLAMA_MODEL", "").strip()
    if explicit:
        hit = _match_installed_model(explicit, installed)
        return [hit or explicit]
    ordered: List[str] = []
    seen: set[str] = set()
    for candidate in OLLAMA_TOOL_MODEL_CANDIDATES:
        hit = _match_installed_model(candidate, installed)
        if hit and hit not in seen:
            ordered.append(hit)
            seen.add(hit)
    for name in installed:
        if name not in seen:
            ordered.append(name)
            seen.add(name)
    return ordered


def _pick_ollama_tool_model(base_url: str) -> Optional[str]:
    models = _list_ollama_tool_models(base_url)
    return models[0] if models else None


def _is_memory_or_capacity_error(text: str) -> bool:
    low = (text or "").lower()
    return any(m in low for m in _MEMORY_ERROR_MARKERS)


def _resolve_agent_runtime() -> Dict[str, Any]:
    """Cloud OpenRouter when keyed (reliable tools + 64K+); else local Ollama with context override."""
    from hermes_cli.config import load_config
    from hermes_cli.runtime_provider import resolve_runtime_provider

    explicit_model = os.environ.get("LUMINARA_AGENT_MODEL", "").strip()
    explicit_provider = os.environ.get("LUMINARA_AGENT_PROVIDER", "").strip()
    from services.ollama_endpoint import get_configured_ollama_base, openai_compat_base_url

    ollama_base = get_configured_ollama_base()
    prefer_raw = os.environ.get("LUMINARA_COPILOT_PREFER_OLLAMA", "").lower()
    if prefer_raw in ("1", "true", "yes"):
        prefer_ollama = True
    elif prefer_raw in ("0", "false", "no"):
        prefer_ollama = False
    else:
        # Default: local Ollama when a tool-capable model is installed.
        prefer_ollama = _pick_ollama_tool_model(ollama_base) is not None

    if explicit_model:
        return resolve_runtime_provider(
            requested=explicit_provider or None,
            target_model=explicit_model,
        )

    if prefer_ollama:
        tool_models = _list_ollama_tool_models(ollama_base)
        if tool_models:
            return {
                "provider": "custom",
                "base_url": openai_compat_base_url(ollama_base),
                "api_key": "ollama",
                "api_mode": "chat_completions",
                "model": tool_models[0],
                "credential_pool": None,
                "_ollama_model_fallbacks": tool_models[1:],
            }

    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        cfg = load_config()
        model_cfg = cfg.get("model") or {}
        if isinstance(model_cfg, dict):
            cfg_model = model_cfg.get("default") or model_cfg.get("model") or ""
            cfg_provider = str(model_cfg.get("provider") or "").strip()
        else:
            cfg_model = str(model_cfg)
            cfg_provider = ""
        target = (
            cfg_model
            or os.environ.get("LUMINARA_COPILOT_MODEL", "").strip()
            or "anthropic/claude-sonnet-4"
        )
        runtime = resolve_runtime_provider(
            requested=explicit_provider or cfg_provider or "openrouter",
            target_model=target,
        )
        if not (runtime.get("model") or "").strip():
            runtime["model"] = target
        return runtime

    tool_models = _list_ollama_tool_models(ollama_base)
    if tool_models:
        return {
            "provider": "custom",
            "base_url": openai_compat_base_url(ollama_base),
            "api_key": "ollama",
            "api_mode": "chat_completions",
            "model": tool_models[0],
            "credential_pool": None,
            "_ollama_model_fallbacks": tool_models[1:],
        }

    cfg = load_config()
    model_cfg = cfg.get("model") or {}
    if isinstance(model_cfg, str):
        cfg_model = model_cfg
        cfg_provider = ""
    else:
        cfg_model = model_cfg.get("default") or model_cfg.get("model") or ""
        cfg_provider = str(model_cfg.get("provider") or "").strip()

    return resolve_runtime_provider(
        requested=explicit_provider or cfg_provider or None,
        target_model=cfg_model or None,
    )


def run_preflight_for_message(
    user_message: str,
    *,
    tool_start_callback: Optional[
        Callable[[str, str, Dict[str, Any]], None]
    ] = None,
) -> str:
    """Auto-detect intent and run matching tools; return context for the agent."""
    _bootstrap_hermes_home()
    from app.services.copilot_intent import (
        detect_intents,
        execute_preflight,
        plan_preflight_actions,
    )

    intents = detect_intents(user_message)
    if not intents:
        return ""
    actions = plan_preflight_actions(user_message, intents)
    if not actions:
        return ""
    context, _results = execute_preflight(
        actions, tool_start_callback=tool_start_callback
    )
    logger.info(
        "Copilot preflight: intents=%s actions=%d",
        intents,
        len(actions),
    )
    return context


def _run_single_agent_turn(
    *,
    runtime: Dict[str, Any],
    system_prompt: str,
    user_message: str,
    conversation_history: Optional[List[Dict[str, Any]]],
    stream_callback: Optional[Callable[[str], None]],
    tool_start_callback: Optional[Callable[[str, str, Dict[str, Any]], None]],
) -> str:
    from hermes_cli.oneshot import _create_session_db_for_oneshot
    from run_agent import AIAgent

    session_db = _create_session_db_for_oneshot()

    def _on_tool_start(tool_call_id: str, name: str, args: Dict[str, Any]) -> None:
        if tool_start_callback:
            try:
                tool_start_callback(tool_call_id, name, args or {})
            except Exception:
                pass

    max_iter = int(os.environ.get("LUMINARA_COPILOT_MAX_ITERATIONS", "20") or "20")
    agent = AIAgent(
        api_key=runtime.get("api_key"),
        base_url=runtime.get("base_url"),
        provider=runtime.get("provider"),
        api_mode=runtime.get("api_mode"),
        model=runtime.get("model") or "",
        max_iterations=max_iter,
        enabled_toolsets=list(COPILOT_TOOLSETS),
        quiet_mode=True,
        platform="cli",
        session_db=session_db,
        credential_pool=runtime.get("credential_pool"),
        skip_memory=True,
        ephemeral_system_prompt=system_prompt,
        tool_start_callback=_on_tool_start if tool_start_callback else None,
    )
    agent.suppress_status_output = True
    agent.stream_delta_callback = stream_callback
    agent.tool_gen_callback = None

    prior: List[Dict[str, Any]] = list(conversation_history or [])
    if (
        prior
        and prior[-1].get("role") == "user"
        and str(prior[-1].get("content") or "").strip() == user_message.strip()
    ):
        prior = prior[:-1]
    result = agent.run_conversation(
        user_message,
        conversation_history=prior or None,
        stream_callback=stream_callback,
    )
    return str(result.get("final_response") or "")


def run_copilot_agent_turn(
    user_message: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
    *,
    stream_callback: Optional[Callable[[str], None]] = None,
    tool_start_callback: Optional[
        Callable[[str, str, Dict[str, Any]], None]
    ] = None,
    preflight_context: Optional[str] = None,
) -> str:
    """Synchronous Hermes agent turn with web/browser toolsets."""
    _bootstrap_hermes_home()
    _ensure_copilot_config()

    from app.services.copilot_intent import (
        build_augmented_prompt,
        synthesize_preflight_reply,
    )

    system_prompt = COPILOT_SYSTEM_PROMPT
    profile = os.environ.get("LUMINARA_PROFILE", "default")
    try:
        from services.luminara_memory.store import format_memory_context

        mem = format_memory_context(profile)
        if mem:
            system_prompt += "\n\n" + mem
    except Exception as exc:
        logger.debug("Memory context skip: %s", exc)

    try:
        from services.luminara_goal_context import (
            format_goal_context,
            infer_project_from_message,
        )

        goal = format_goal_context(
            profile,
            task_label=user_message[:240],
            project_label=infer_project_from_message(user_message),
        )
        system_prompt += "\n\n" + goal
    except Exception as exc:
        logger.debug("Goal context skip: %s", exc)

    try:
        from app.db.session import session_scope
        from app.services.copilot_outreach_actions import try_outreach_action

        with session_scope() as db:
            outreach_reply = try_outreach_action(
                user_message, profile_id=profile, db_session=db
            )
        if outreach_reply:
            logger.info("Copilot outreach action handled deterministically")
            if stream_callback:
                for i in range(0, len(outreach_reply), 200):
                    stream_callback(outreach_reply[i : i + 200])
            return outreach_reply
    except Exception as exc:
        logger.debug("Outreach action skip: %s", exc)

    if preflight_context is None and os.environ.get(
        "LUMINARA_COPILOT_AUTO_PREFLIGHT", "1"
    ).lower() not in ("0", "false", "no"):
        preflight_context = run_preflight_for_message(
            user_message, tool_start_callback=tool_start_callback
        )
    if preflight_context:
        addon, _ = build_augmented_prompt(user_message, preflight_context)
        system_prompt += addon

    synthesis_first = os.environ.get(
        "LUMINARA_COPILOT_SYNTHESIS_FIRST", "1"
    ).lower() not in ("0", "false", "no")
    if synthesis_first and preflight_context:
        from app.services.copilot_intent import detect_intents

        if "lead_research" in detect_intents(user_message):
            synthesized = synthesize_preflight_reply(user_message, preflight_context)
            if synthesized:
                logger.info("Copilot synthesis-first (lead research)")
                if stream_callback:
                    for i in range(0, len(synthesized), 200):
                        stream_callback(synthesized[i : i + 200])
                return synthesized

    runtime = _resolve_agent_runtime()
    fallbacks: List[str] = list(runtime.pop("_ollama_model_fallbacks", None) or [])
    models_to_try = [str(runtime.get("model") or "")]
    for m in fallbacks:
        if m and m not in models_to_try:
            models_to_try.append(m)

    last_error = ""
    for model_name in models_to_try:
        if not model_name:
            continue
        attempt_runtime = {**runtime, "model": model_name}
        logger.info(
            "Copilot agent: provider=%s model=%s base_url=%s",
            attempt_runtime.get("provider"),
            model_name,
            attempt_runtime.get("base_url"),
        )
        try:
            text = _run_single_agent_turn(
                runtime=attempt_runtime,
                system_prompt=system_prompt,
                user_message=user_message,
                conversation_history=conversation_history,
                stream_callback=stream_callback,
                tool_start_callback=tool_start_callback,
            )
        except Exception as exc:
            last_error = str(exc)
            logger.warning("Copilot agent failed on %s: %s", model_name, exc)
            continue
        if _is_memory_or_capacity_error(text):
            last_error = text
            logger.warning("Copilot OOM on %s, trying smaller model", model_name)
            continue
        if text.strip():
            return text
        last_error = text or "empty response"

    if preflight_context:
        synthesized = synthesize_preflight_reply(user_message, preflight_context)
        if synthesized:
            logger.info("Copilot using preflight synthesis (agent unavailable)")
            if stream_callback:
                for i in range(0, len(synthesized), 200):
                    stream_callback(synthesized[i : i + 200])
            return synthesized

    if last_error:
        return (
            f"Could not run the local AI model ({last_error}). "
            "Web search ran successfully — restart the backend or set "
            "LUMINARA_COPILOT_OLLAMA_MODEL to a smaller tool model "
            "(e.g. wesjos/Qwen3-4B-toolcall:q4_k_m)."
        )
    return ""
