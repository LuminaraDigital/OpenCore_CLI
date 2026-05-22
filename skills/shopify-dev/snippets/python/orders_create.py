"""Create a draft order or completed order programmatically."""

from __future__ import annotations

from typing import Any, Dict, List

import shopify

from auth_session import activate_session, clear_session


def create_draft_order(
    line_items: List[Dict[str, Any]],
    customer_email: str | None = None,
    note: str = "",
) -> shopify.DraftOrder:
    """line_items: [{"variant_id": 123, "quantity": 1}, ...]"""
    activate_session()
    try:
        draft = shopify.DraftOrder()
        draft.line_items = line_items
        draft.note = note
        if customer_email:
            draft.email = customer_email
        if not draft.save():
            raise RuntimeError(draft.errors.full_messages())
        return draft
    finally:
        clear_session()


def complete_draft_order(draft_order_id: int) -> shopify.Order:
    activate_session()
    try:
        draft = shopify.DraftOrder.find(draft_order_id)
        order = draft.complete()
        return order
    finally:
        clear_session()
