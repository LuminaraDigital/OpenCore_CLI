"""Adjust inventory at a location."""

from __future__ import annotations

import shopify

from auth_session import activate_session, clear_session


def set_inventory_level(
    inventory_item_id: int,
    location_id: int,
    available: int,
) -> shopify.InventoryLevel:
    activate_session()
    try:
        result = shopify.InventoryLevel.set(
            location_id=location_id,
            inventory_item_id=inventory_item_id,
            available=available,
        )
        return result
    finally:
        clear_session()


def adjust_inventory(
    inventory_item_id: int,
    location_id: int,
    delta: int,
) -> shopify.InventoryLevel:
    activate_session()
    try:
        return shopify.InventoryLevel.adjust(
            location_id=location_id,
            inventory_item_id=inventory_item_id,
            available_adjustment=delta,
        )
    finally:
        clear_session()
