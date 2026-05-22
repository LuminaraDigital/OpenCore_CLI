"""Telegram bot — launch Mini App + optional initData validation."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.parse
from typing import Optional

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
MINIAPP_URL = os.getenv("FRONTEND_URL", "https://your-app.vercel.app")


def validate_init_data(init_data: str, bot_token: str) -> bool:
    """Validate Telegram WebApp initData (https://core.telegram.org/bots/webapps#validating-data)."""
    parsed = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        return False
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    computed = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, received_hash)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [
        [
            InlineKeyboardButton(
                text="Open Mini App",
                web_app=WebAppInfo(url=MINIAPP_URL),
            )
        ]
    ]
    await update.message.reply_text(
        "Welcome! Tap below to open the TON Mini App.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Example: validate initData passed as command arg (for testing)."""
    if not context.args:
        await update.message.reply_text("Usage: /whoami <initData>")
        return
    init_data = " ".join(context.args)
    ok = validate_init_data(init_data, BOT_TOKEN)
    await update.message.reply_text("initData valid" if ok else "initData invalid")


def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("Set BOT_TOKEN in .env")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("whoami", whoami))
    app.run_polling()


if __name__ == "__main__":
    main()
