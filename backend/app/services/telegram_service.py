"""Outbound Telegram Bot HTTP Dispatcher with sandbox fallback (BR-CAT-03, BR-SUP-02, FR-074)."""

import httpx

from app.core.config import settings


async def send_telegram_message(chat_id: str, text: str, inline_buttons: list[list[dict]] | None = None) -> tuple[bool, str]:
    """Send a message via Telegram Bot API if TELEGRAM_BOT_TOKEN is configured; otherwise simulate in sandbox."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token or token.startswith("sandbox"):
        return True, "sandbox_simulated"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload: dict = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if inline_buttons:
        payload["reply_markup"] = {"inline_keyboard": inline_buttons}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                return True, ""
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}"
    except Exception as exc:
        return False, str(exc)[:200]
