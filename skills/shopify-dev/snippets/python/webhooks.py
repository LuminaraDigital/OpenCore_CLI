"""Register and verify Shopify webhooks (Flask example)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from typing import Callable

import shopify
from flask import Flask, abort, request

from auth_session import activate_session, clear_session

WEBHOOK_SECRET = os.environ.get("SHOPIFY_API_SECRET", "")
app = Flask(__name__)


def verify_hmac(data: bytes, hmac_header: str) -> bool:
    digest = hmac.new(
        WEBHOOK_SECRET.encode("utf-8"),
        data,
        hashlib.sha256,
    ).digest()
    computed = base64.b64encode(digest).decode()
    return hmac.compare_digest(computed, hmac_header)


def register_webhook(topic: str, address: str) -> shopify.Webhook:
    activate_session()
    try:
        hook = shopify.Webhook()
        hook.topic = topic
        hook.address = address
        hook.format = "json"
        if not hook.save():
            raise RuntimeError(hook.errors.full_messages())
        return hook
    finally:
        clear_session()


@app.post("/webhooks/shopify")
def shopify_webhook() -> tuple[str, int]:
    raw = request.get_data()
    sig = request.headers.get("X-Shopify-Hmac-Sha256", "")
    if not verify_hmac(raw, sig):
        abort(401)
    topic = request.headers.get("X-Shopify-Topic", "")
    payload = request.get_json(silent=True) or {}
    dispatch_webhook(topic, payload)
    return "", 200


def dispatch_webhook(topic: str, payload: dict) -> None:
    if topic == "orders/create":
        handle_order_created(payload)
    elif topic == "orders/paid":
        handle_payment_processed(payload)


def handle_order_created(order: dict) -> None:
    print("New order", order.get("id"), order.get("email"))


def handle_payment_processed(order: dict) -> None:
    print("Paid order", order.get("id"), order.get("total_price"))


if __name__ == "__main__":
    # register_webhook("orders/create", "https://api.example.com/webhooks/shopify")
    app.run(port=5000)
