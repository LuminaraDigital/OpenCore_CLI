"""Ollama-native tool calling helpers.

Ollama documents tool results as ``role: tool`` with ``tool_name`` (see
https://docs.ollama.com/capabilities/tool-calling). The OpenAI-compatible
``/v1`` shim usually accepts ``name`` + ``tool_call_id``, but some models
emit tool calls as XML/JSON inside ``content`` instead of structured
``tool_calls`` — same pattern as ``agent.copilot_acp_client``.

Used by the Hermes agent loop and Luminara copilot when ``base_url`` points
at a local Ollama instance.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple
from agent.model_metadata import is_local_endpoint
from agent.transports.types import ToolCall, build_tool_call

_TOOL_CALL_BLOCK_RE = re.compile(
    r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.DOTALL
)
_TOOL_CALL_JSON_RE = re.compile(
    r'\{\s*"id"\s*:\s*"[^"]+"\s*,\s*"type"\s*:\s*"function"\s*,\s*"function"\s*:\s*\{.*?\}\s*\}',
    re.DOTALL,
)
def is_ollama_endpoint(base_url: str) -> bool:
    """True when ``base_url`` targets Ollama or an OLOL-compatible proxy."""
    try:
        from services.ollama_endpoint import is_ollama_base_url

        return is_ollama_base_url(base_url)
    except Exception:
        if not base_url:
            return False
        low = base_url.lower()
        return "ollama" in low or ":11434" in low or is_local_endpoint(base_url)


def _tool_call_id_from_dict(obj: dict[str, Any], index: int) -> str:
    for key in ("id", "call_id"):
        val = obj.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    fn = obj.get("function")
    if isinstance(fn, dict):
        name = fn.get("name", "")
        args = fn.get("arguments", {})
        if not isinstance(args, str):
            args = json.dumps(args, ensure_ascii=False)
        return f"ollama_call_{index}_{name}_{hash(args) & 0xFFFF:x}"


def _parse_tool_call_object(obj: dict[str, Any], index: int) -> Optional[ToolCall]:
    fn = obj.get("function")
    if not isinstance(fn, dict):
        return None
    fn_name = fn.get("name")
    if not isinstance(fn_name, str) or not fn_name.strip():
        return None
    fn_args = fn.get("arguments", "{}")
    if isinstance(fn_args, dict):
        args_str = json.dumps(fn_args, ensure_ascii=False)
    elif isinstance(fn_args, str):
        args_str = fn_args
    else:
        args_str = json.dumps(fn_args, ensure_ascii=False)
    call_id = _tool_call_id_from_dict(obj, index)
    return build_tool_call(call_id, fn_name.strip(), args_str)


def recover_tool_calls_from_content(
    content: str | None,
    existing: list[ToolCall] | None = None,
) -> tuple[list[ToolCall] | None, str]:
    """Parse XML/JSON tool-call leaks from assistant ``content``.

    Returns ``(tool_calls, cleaned_content)``. When nothing is recovered,
    ``tool_calls`` is ``existing`` (may be None) and content is unchanged.
    """
    if existing:
        return existing, (content or "").strip()

    if not isinstance(content, str) or not content.strip():
        return existing, (content or "").strip()

    extracted: list[ToolCall] = []
    consumed_spans: list[tuple[int, int]] = []

    def _try_add(raw_json: str) -> None:
        try:
            obj = json.loads(raw_json)
        except json.JSONDecodeError:
            return
        if not isinstance(obj, dict):
            return
        tc = _parse_tool_call_object(obj, len(extracted) + 1)
        if tc:
            extracted.append(tc)

    for m in _TOOL_CALL_BLOCK_RE.finditer(content):
        _try_add(m.group(1))
        consumed_spans.append((m.start(), m.end()))

    if not extracted:
        for m in _TOOL_CALL_JSON_RE.finditer(content):
            _try_add(m.group(0))
            consumed_spans.append((m.start(), m.end()))

    if not extracted:
        return existing, content.strip()

    consumed_spans.sort()
    merged: list[tuple[int, int]] = []
    for start, end in consumed_spans:
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))

    parts: list[str] = []
    cursor = 0
    for start, end in merged:
        if cursor < start:
            parts.append(content[cursor:start])
        cursor = max(cursor, end)
    if cursor < len(content):
        parts.append(content[cursor:])

    cleaned = "\n".join(p.strip() for p in parts if p and p.strip()).strip()
    return extracted, cleaned


def _index_tool_names(messages: List[Dict[str, Any]]) -> Dict[str, str]:
    """Map tool_call_id → function name from assistant turns."""
    out: Dict[str, str] = {}
    for msg in messages:
        if msg.get("role") != "assistant":
            continue
        for tc in msg.get("tool_calls") or []:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function")
            if not isinstance(fn, dict):
                continue
            name = fn.get("name")
            if not isinstance(name, str) or not name.strip():
                continue
            for key in ("id", "call_id"):
                cid = tc.get(key)
                if isinstance(cid, str) and cid.strip():
                    out[cid.strip()] = name.strip()
    return out


def adapt_api_messages_for_ollama(
    messages: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Ensure tool messages include ``tool_name`` for Ollama replay.

    OpenAI-style ``name`` is mirrored to ``tool_name``. When only
    ``tool_call_id`` is present, the name is resolved from the preceding
    assistant ``tool_calls`` list.
    """
    id_to_name = _index_tool_names(messages)
    adapted: List[Dict[str, Any]] = []
    for msg in messages:
        if msg.get("role") != "tool":
            adapted.append(msg)
            continue
        copy = dict(msg)
        name = copy.get("tool_name") or copy.get("name")
        if not isinstance(name, str) or not name.strip():
            cid = copy.get("tool_call_id")
            if isinstance(cid, str) and cid.strip():
                name = id_to_name.get(cid.strip())
        if isinstance(name, str) and name.strip():
            copy["tool_name"] = name.strip()
            copy.setdefault("name", name.strip())
        adapted.append(copy)
    return adapted


def normalize_tool_calls_from_api(
    raw_tool_calls: list[Any] | None,
) -> list[ToolCall] | None:
    """Coerce OpenAI SDK / Ollama-compat tool_calls to ``ToolCall`` list."""
    if not raw_tool_calls:
        return None
    out: list[ToolCall] = []
    for idx, tc in enumerate(raw_tool_calls):
        if hasattr(tc, "function"):
            fn = tc.function
            fn_name = getattr(fn, "name", "") or ""
            fn_args = getattr(fn, "arguments", "{}")
            tc_id = getattr(tc, "id", None)
        elif isinstance(tc, dict):
            fn = tc.get("function") or {}
            fn_name = fn.get("name", "") if isinstance(fn, dict) else ""
            fn_args = fn.get("arguments", "{}") if isinstance(fn, dict) else "{}"
            tc_id = tc.get("id") or tc.get("call_id")
        else:
            continue
        if isinstance(fn_args, dict):
            fn_args = json.dumps(fn_args, ensure_ascii=False)
        elif fn_args is None:
            fn_args = "{}"
        else:
            fn_args = str(fn_args)
        if not isinstance(tc_id, str) or not tc_id.strip():
            tc_id = f"ollama_call_{idx + 1}"
        out.append(build_tool_call(tc_id, fn_name, fn_args))
    return out or None
