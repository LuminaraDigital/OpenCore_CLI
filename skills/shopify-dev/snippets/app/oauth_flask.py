"""Shopify public app OAuth (Flask) — install + token storage stub."""

from __future__ import annotations

import hashlib
import hmac
import os
from urllib.parse import urlencode

from flask import Flask, redirect, request, session

API_KEY = os.environ["SHOPIFY_API_KEY"]
API_SECRET = os.environ["SHOPIFY_API_SECRET"]
SCOPES = os.getenv("SHOPIFY_SCOPES", "read_products,write_products")
APP_URL = os.environ["SHOPIFY_APP_URL"]  # https://your-app.example.com

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]


def verify_hmac(params: dict) -> bool:
    params = {k: v for k, v in params.items() if k != "hmac"}
    encoded = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
    digest = hmac.new(API_SECRET.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, request.args.get("hmac", ""))


@app.get("/auth")
def auth_begin():
    shop = request.args.get("shop", "")
    if not shop.endswith(".myshopify.com"):
        return "Invalid shop", 400
    state = os.urandom(16).hex()
    session["oauth_state"] = state
    query = urlencode(
        {
            "client_id": API_KEY,
            "scope": SCOPES,
            "redirect_uri": f"{APP_URL}/auth/callback",
            "state": state,
        }
    )
    return redirect(f"https://{shop}/admin/oauth/authorize?{query}")


@app.get("/auth/callback")
def auth_callback():
    if not verify_hmac(request.args.to_dict()):
        return "HMAC failed", 401
    if request.args.get("state") != session.get("oauth_state"):
        return "Invalid state", 400
    shop = request.args["shop"]
    code = request.args["code"]
    # Exchange code for access token via POST to /admin/oauth/access_token
    # Store token keyed by shop in DB — see Shopify OAuth docs
    return f"App installed on {shop} — implement token exchange", 200
