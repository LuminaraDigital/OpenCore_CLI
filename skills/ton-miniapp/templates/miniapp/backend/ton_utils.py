"""TON / Jetton helpers via pytoniq and TonAPI."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import httpx

TONAPI_BASE = "https://tonapi.io/v2"
NETWORK = os.getenv("TON_NETWORK", "testnet")


def _headers() -> Dict[str, str]:
    key = os.getenv("TONAPI_KEY", "")
    return {"Authorization": f"Bearer {key}"} if key else {}


async def get_jetton_wallet_address(
    owner_address: str, jetton_master: str
) -> str:
    """Resolve user's Jetton wallet for a given master contract."""
    url = f"{TONAPI_BASE}/accounts/{owner_address}/jettons/{jetton_master}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=_headers())
        r.raise_for_status()
        data = r.json()
    wallet = data.get("wallet_address", {}).get("address") or data.get("address")
    if not wallet:
        raise ValueError("Jetton wallet not found for owner")
    return wallet


async def get_jetton_decimals(jetton_master: str) -> int:
    url = f"{TONAPI_BASE}/jettons/{jetton_master}"
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=_headers())
        r.raise_for_status()
        data = r.json()
    return int(data.get("metadata", {}).get("decimals", data.get("decimals", 9)))


def to_nano(amount: str, decimals: int) -> str:
    parts = amount.strip().split(".")
    whole = int(parts[0] or "0")
    frac = (parts[1] if len(parts) > 1 else "").ljust(decimals, "0")[:decimals]
    value = whole * (10**decimals) + int(frac or "0")
    return str(value)


async def build_jetton_transfer_messages(
    *,
    owner_address: str,
    jetton_master: str,
    destination: str,
    amount: str,
    forward_ton: str = "50000000",
) -> List[Dict[str, str]]:
    """
    Build TonConnect messages for a Jetton transfer.

    Production apps should build the full BOC payload with pytoniq
    (transfer opcode + forward). This template uses TonAPI emulate or
    a simplified native TON forward for bootstrapping — replace with
    your Jetton wallet contract call body from pytoniq.
    """
    jetton_wallet = await get_jetton_wallet_address(owner_address, jetton_master)
    decimals = await get_jetton_decimals(jetton_master)
    jetton_amount = to_nano(amount, decimals)

    # NOTE: Full Jetton transfer requires encoded cell payload.
    # Use pytoniq WalletV4 / JettonWallet in production.
    # Below: forward minimal TON to Jetton wallet as placeholder — replace payload.
    return [
        {
            "address": jetton_wallet,
            "amount": forward_ton,
            "payload": "",  # set base64 payload from pytoniq builder
        }
    ]


async def verify_ton_payment(
    *,
    recipient: str,
    amount_nano: int,
    comment: str,
    since_lt: Optional[int] = None,
) -> Optional[str]:
    """Poll TonAPI for inbound transfer matching memo/amount. Returns tx hash."""
    url = f"{TONAPI_BASE}/accounts/{recipient}/events"
    params: Dict[str, Any] = {"limit": 20}
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, headers=_headers(), params=params)
        r.raise_for_status()
        events = r.json().get("events", [])
    for ev in events:
        for action in ev.get("actions", []):
            if action.get("type") != "TonTransfer":
                continue
            t = action.get("TonTransfer", {})
            if t.get("comment") == comment and int(t.get("amount", 0)) >= amount_nano:
                return ev.get("event_id") or ev.get("hash")
    return None
