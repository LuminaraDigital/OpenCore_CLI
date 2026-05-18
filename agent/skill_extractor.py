"""Experience distillation — suggest saving successful workflows as skills."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

MIN_TOOL_CALLS = 3


def count_tool_calls(messages: List[Dict[str, Any]]) -> int:
    """Count assistant tool calls in the current message list."""
    total = 0
    for msg in messages:
        if msg.get("role") != "assistant":
            continue
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            total += len(tool_calls)
            continue
        # Legacy function_call shape
        if msg.get("function_call"):
            total += 1
    return total


def _summarize_task(user_message: Any, max_len: int = 120) -> str:
    if isinstance(user_message, list):
        parts = []
        for block in user_message:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        text = " ".join(parts)
    else:
        text = str(user_message or "")
    text = " ".join(text.split())
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text or "this task"


def build_skill_distillation_hint(
    *,
    user_message: Any,
    messages: List[Dict[str, Any]],
    completed: bool,
    interrupted: bool,
    skill_manage_available: bool,
) -> Optional[str]:
    """Return a user-visible nudge to save the workflow as a skill, or None."""
    if interrupted or not completed or not skill_manage_available:
        return None
    if count_tool_calls(messages) <= MIN_TOOL_CALLS:
        return None

    task = _summarize_task(user_message)
    return (
        f"\n\n---\nI just completed **{task}**. "
        "Want me to save this as a reusable skill for next time? "
        "I can use `skill_manage` with `action='create'` if you'd like."
    )


def maybe_append_skill_distillation(
    final_response: Optional[str],
    *,
    user_message: Any,
    messages: List[Dict[str, Any]],
    completed: bool,
    interrupted: bool,
    skill_manage_available: bool,
) -> Optional[str]:
    """Append distillation hint to the assistant response when appropriate."""
    hint = build_skill_distillation_hint(
        user_message=user_message,
        messages=messages,
        completed=completed,
        interrupted=interrupted,
        skill_manage_available=skill_manage_available,
    )
    if not hint:
        return final_response
    if final_response and hint.strip() in str(final_response):
        return final_response
    base = (final_response or "").rstrip()
    return f"{base}{hint}" if base else hint.lstrip()
