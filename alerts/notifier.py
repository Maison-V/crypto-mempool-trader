import asyncio
import os
from datetime import datetime
from typing import Optional

import aiohttp

from core.logger import setup_logger
from core.types import Signal


class AlertNotifier:
    def __init__(self):
        self.logger = setup_logger("alerts")
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.webhook_url = os.getenv("WEBHOOK_URL")
        self.session: Optional[aiohttp.ClientSession] = None

    async def start(self):
        self.session = aiohttp.ClientSession()

    async def send_signal(self, signal: Signal):
        msg = self._format_signal(signal)
        self.logger.info(f"ALERT: {msg[:100]}...")

        if self.bot_token and self.chat_id:
            await self._send_telegram(msg)

        if self.webhook_url:
            await self._send_webhook(signal)

    def _format_signal(self, s: Signal) -> str:
        emoji_map = {
            "whale_transfer": "\U0001F40B",
            "dex_swap": "\U0001F504",
            "arbitrage": "\U00002696",
            "price_spike": "\U000026A1",
            "liquidation": "\U0001F4A5",
            "lp_change": "\U0001F4CA",
        }
        emoji = emoji_map.get(s.type.value, "\U0001F4AC")

        lines = [
            f"{emoji} *APEX SIGNAL*",
            f"Type: `{s.type.value}`",
            f"Symbol: `{s.symbol}`",
            f"Side: `{s.side.value.upper()}`",
            f"Confidence: `{s.confidence:.0%}`",
            f"Entry: `${s.entry_price:.4f}`",
            f"Target: `${s.target_price:.4f}`",
            f"Stop: `${s.stop_loss:.4f}`",
            f"Reason: {s.reason}",
        ]
        if s.value_usd:
            lines.insert(3, f"Value: `${s.value_usd:,.0f}`")
        if s.tx_hash:
            lines.append(f"Tx: `{s.tx_hash[:20]}...`")
        if s.chain:
            lines.append(f"Chain: `{s.chain.value}`")

        return "\n".join(lines)

    async def _send_telegram(self, msg: str):
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": msg,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }
        try:
            async with self.session.post(url, json=payload) as resp:
                if resp.status != 200:
                    self.logger.warning(f"Telegram send failed: {resp.status}")
        except Exception as e:
            self.logger.error(f"Telegram error: {e}")

    async def _send_webhook(self, signal: Signal):
        try:
            async with self.session.post(
                self.webhook_url, json={
                    "type": signal.type.value,
                    "symbol": signal.symbol,
                    "side": signal.side.value,
                    "price": signal.entry_price,
                    "reason": signal.reason,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            ) as resp:
                if resp.status not in (200, 201, 204):
                    self.logger.warning(f"Webhook send failed: {resp.status}")
        except Exception as e:
            self.logger.error(f"Webhook error: {e}")

    async def stop(self):
        if self.session:
            await self.session.close()
