"""TON Pay: invoices + webhook / poll confirmation."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Optional

from ton_utils import to_nano, verify_ton_payment

STORE_PATH = Path(os.getenv("INVOICE_STORE", "invoices.json"))
MERCHANT_WALLET = os.getenv("MERCHANT_WALLET", "")


@dataclass
class Invoice:
    id: str
    amount_ton: str
    amount_nano: int
    comment: str
    status: str  # pending | paid | expired
    created_at: float
    paid_tx: Optional[str] = None


def _load() -> Dict[str, Invoice]:
    if not STORE_PATH.exists():
        return {}
    raw = json.loads(STORE_PATH.read_text(encoding="utf-8"))
    return {k: Invoice(**v) for k, v in raw.items()}


def _save(data: Dict[str, Invoice]) -> None:
    STORE_PATH.write_text(
        json.dumps({k: asdict(v) for k, v in data.items()}, indent=2),
        encoding="utf-8",
    )


def create_invoice(amount_ton: str, order_id: Optional[str] = None) -> Invoice:
    inv_id = order_id or secrets.token_hex(8)
    comment = f"pay:{inv_id}"
    amount_nano = int(to_nano(amount_ton, 9))
    inv = Invoice(
        id=inv_id,
        amount_ton=amount_ton,
        amount_nano=amount_nano,
        comment=comment,
        status="pending",
        created_at=time.time(),
    )
    data = _load()
    data[inv_id] = inv
    _save(data)
    return inv


def get_invoice(inv_id: str) -> Optional[Invoice]:
    return _load().get(inv_id)


def mark_paid(inv_id: str, tx_ref: str) -> None:
    data = _load()
    if inv_id not in data:
        return
    data[inv_id].status = "paid"
    data[inv_id].paid_tx = tx_ref
    _save(data)


async def poll_invoice(inv_id: str) -> Invoice:
    inv = get_invoice(inv_id)
    if not inv or inv.status != "pending":
        return inv
    if not MERCHANT_WALLET:
        return inv
    tx = await verify_ton_payment(
        recipient=MERCHANT_WALLET,
        amount_nano=inv.amount_nano,
        comment=inv.comment,
    )
    if tx:
        mark_paid(inv_id, tx)
        inv = get_invoice(inv_id)
    return inv


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    secret = os.getenv("WEBHOOK_SECRET", "")
    if not secret:
        return False
    expected = hashlib.sha256(secret.encode() + body).hexdigest()
    return secrets.compare_digest(expected, signature)


def handle_tonapi_webhook(payload: Dict[str, Any]) -> None:
    """Parse TonAPI webhook payload and mark matching invoices paid."""
    # Shape varies by TonAPI version — adapt to your subscription events.
    comment = payload.get("comment") or payload.get("memo")
    amount = int(payload.get("amount", 0))
    if not comment or not str(comment).startswith("pay:"):
        return
    inv_id = str(comment).split(":", 1)[1]
    inv = get_invoice(inv_id)
    if inv and amount >= inv.amount_nano:
        mark_paid(inv_id, payload.get("tx_hash", "webhook"))
