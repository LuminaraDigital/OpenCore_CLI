"""Tests for agent.skill_extractor."""

from agent.skill_extractor import (
    build_skill_distillation_hint,
    count_tool_calls,
)


def test_count_tool_calls() -> None:
    messages = [
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "tool_calls": [{"id": "1"}, {"id": "2"}, {"id": "3"}, {"id": "4"}],
        },
    ]
    assert count_tool_calls(messages) == 4


def test_hint_requires_success_and_tools() -> None:
    messages = [
        {"role": "assistant", "tool_calls": [{"id": "1"}, {"id": "2"}, {"id": "3"}, {"id": "4"}]},
    ]
    hint = build_skill_distillation_hint(
        user_message="Build a Shopify export script",
        messages=messages,
        completed=True,
        interrupted=False,
        skill_manage_available=True,
    )
    assert hint is not None
    assert "reusable skill" in hint.lower()

    assert build_skill_distillation_hint(
        user_message="hi",
        messages=[{"role": "assistant", "tool_calls": [{"id": "1"}]}],
        completed=True,
        interrupted=False,
        skill_manage_available=True,
    ) is None
