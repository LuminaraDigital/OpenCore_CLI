"""FastAPI backend for TON Mini App."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ton_pay import create_invoice, get_invoice, handle_tonapi_webhook, poll_invoice, verify_webhook_signature
from ton_utils import build_jetton_transfer_messages

load_dotenv()

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

app = FastAPI(title="TON Mini App API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class JettonPayloadRequest(BaseModel):
    owner_address: str
    jetton_master: str
    destination: str
    amount: str = Field(..., description="Human-readable amount")


class JettonPayloadResponse(BaseModel):
    messages: List[Dict[str, str]]


class CreateInvoiceRequest(BaseModel):
    amount_ton: str
    order_id: Optional[str] = None


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/ton/jetton-transfer-payload", response_model=JettonPayloadResponse)
async def jetton_transfer_payload(body: JettonPayloadRequest) -> JettonPayloadResponse:
    messages = await build_jetton_transfer_messages(
        owner_address=body.owner_address,
        jetton_master=body.jetton_master,
        destination=body.destination,
        amount=body.amount,
    )
    return JettonPayloadResponse(messages=messages)


@app.post("/pay/invoice")
async def pay_create_invoice(body: CreateInvoiceRequest) -> Dict[str, Any]:
    inv = create_invoice(body.amount_ton, body.order_id)
    merchant = os.getenv("MERCHANT_WALLET", "")
    return {
        "invoice_id": inv.id,
        "amount_ton": inv.amount_ton,
        "amount_nano": inv.amount_nano,
        "comment": inv.comment,
        "merchant_wallet": merchant,
        "status": inv.status,
    }


@app.get("/pay/invoice/{invoice_id}")
async def pay_get_invoice(invoice_id: str) -> Dict[str, Any]:
    inv = await poll_invoice(invoice_id)
    if not inv:
        raise HTTPException(404, "Invoice not found")
    return {
        "invoice_id": inv.id,
        "status": inv.status,
        "paid_tx": inv.paid_tx,
        "comment": inv.comment,
        "merchant_wallet": os.getenv("MERCHANT_WALLET", ""),
    }


@app.post("/pay/webhook")
async def pay_webhook(
    request: Request,
    x_tonapi_signature: Optional[str] = Header(None),
) -> Dict[str, str]:
    body = await request.body()
    if x_tonapi_signature and not verify_webhook_signature(body, x_tonapi_signature):
        raise HTTPException(401, "Invalid signature")
    payload = await request.json()
    handle_tonapi_webhook(payload)
    return {"ok": "true"}
