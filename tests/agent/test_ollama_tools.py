"""Tests for Ollama tool-calling helpers (no live Ollama required)."""

import json

from agent.ollama_tools import (
    adapt_api_messages_for_ollama,
    is_ollama_endpoint,
    recover_tool_calls_from_content,
)
from agent.transports.types import ToolCall


def test_is_ollama_endpoint_local():
    assert is_ollama_endpoint("http://127.0.0.1:11434/v1")
    assert is_ollama_endpoint("http://localhost:11434")
    assert not is_ollama_endpoint("https://api.openai.com/v1")


def test_adapt_tool_messages_adds_tool_name():
    messages = [
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "web_search", "arguments": "{}"},
                }
            ],
        },
        {
            "role": "tool",
            "tool_call_id": "call_1",
            "name": "web_search",
            "content": '{"success": true}',
        },
    ]
    out = adapt_api_messages_for_ollama(messages)
    assert out[1].get("tool_name") == "web_search"


def test_recover_tool_call_from_xml_block():
    content = (
        "Searching now.\n"
        '<tool_call>\n'
        '{"id": "tc1", "type": "function", "function": {"name": "web_search", "arguments": "{\\"query\\": \\"pizza\\"}"}}\n'
        "</tool_call>"
    )
    calls, cleaned = recover_tool_calls_from_content(content, None)
    assert calls is not None
    assert len(calls) == 1
    assert calls[0].function.name == "web_search"
    args = json.loads(calls[0].function.arguments)
    assert args.get("query") == "pizza"
    assert "<tool_call>" not in cleaned


def test_recover_skips_when_structured_calls_present():
    existing = [
        ToolCall(id="x", name="read_file", arguments="{}", provider_data=None)
    ]
    content = '<tool_call>{"function": {"name": "other"}}</tool_call>'
    calls, cleaned = recover_tool_calls_from_content(content, existing)
    assert calls is existing
    assert cleaned == content
