"""List, create, and update products via ShopifyAPI."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import shopify

from auth_session import activate_session, clear_session


def list_products(limit: int = 50) -> List[shopify.Product]:
    activate_session()
    try:
        return shopify.Product.find(limit=limit)
    finally:
        clear_session()


def create_product(
    title: str,
    body_html: str = "",
    vendor: str = "Luminara",
    product_type: str = "",
    tags: Optional[List[str]] = None,
    variants: Optional[List[Dict[str, Any]]] = None,
) -> shopify.Product:
    activate_session()
    try:
        product = shopify.Product()
        product.title = title
        product.body_html = body_html
        product.vendor = vendor
        product.product_type = product_type
        if tags:
            product.tags = ", ".join(tags)
        product.variants = variants or [
            {"price": "0.00", "sku": "", "inventory_management": "shopify"}
        ]
        if product.save():
            return product
        raise RuntimeError(product.errors.full_messages())
    finally:
        clear_session()


def update_product(
    product_id: int,
    *,
    title: Optional[str] = None,
    body_html: Optional[str] = None,
    tags: Optional[List[str]] = None,
) -> shopify.Product:
    activate_session()
    try:
        product = shopify.Product.find(product_id)
        if title is not None:
            product.title = title
        if body_html is not None:
            product.body_html = body_html
        if tags is not None:
            product.tags = ", ".join(tags)
        if not product.save():
            raise RuntimeError(product.errors.full_messages())
        return product
    finally:
        clear_session()


if __name__ == "__main__":
    for p in list_products(5):
        print(p.id, p.title)
