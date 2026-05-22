"""Shopify Admin API session setup (custom app access token)."""

from __future__ import annotations

import os

import shopify

SHOP_URL = os.environ["SHOPIFY_SHOP"]  # e.g. my-store.myshopify.com
ACCESS_TOKEN = os.environ["SHOPIFY_ACCESS_TOKEN"]
API_VERSION = os.getenv("SHOPIFY_API_VERSION", "2025-01")


def activate_session() -> shopify.Session:
    session = shopify.Session(SHOP_URL, API_VERSION, ACCESS_TOKEN)
    shopify.ShopifyResource.activate_session(session)
    return session


def clear_session() -> None:
    shopify.ShopifyResource.clear_session()


if __name__ == "__main__":
    activate_session()
    shop = shopify.Shop.current()
    print(shop.name, shop.email)
    clear_session()
