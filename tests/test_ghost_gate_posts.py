"""Batch gate Ghost posts."""

from __future__ import annotations

from unittest.mock import MagicMock

from services.ghost_cms.gate_posts import gate_posts_batch


def test_gate_posts_batch_by_ids():
    client = MagicMock()
    client.gate_post_paid.return_value = {"posts": [{"visibility": "paid"}]}
    out = gate_posts_batch(post_ids=["a", "b"], client=client)
    assert out["count"] == 2
    assert client.gate_post_paid.call_count == 2


def test_gate_posts_batch_auto_select():
    client = MagicMock()
    client.list_posts.return_value = {
        "posts": [
            {"id": "1", "slug": "one", "visibility": "public"},
            {"id": "2", "slug": "two", "visibility": "public"},
        ]
    }
    client.gate_post_paid.return_value = {"posts": [{"visibility": "paid"}]}
    out = gate_posts_batch(limit=2, client=client)
    assert out["count"] == 2
    assert out["gated"][0]["slug"] == "one"
