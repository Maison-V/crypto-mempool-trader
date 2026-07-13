import asyncio
import json
from typing import Optional

import aiohttp

from core.types import CEXTicker
from feeds.base import PriceFeed


STREAMS = [
    "btcusdt@trade", "ethusdt@trade", "solusdt@trade",
    "bnbusdt@trade", "arbusdt@trade", "dogeusdt@trade",
    "xrpusdt@trade", "adausdt@trade", "avaxusdt@trade",
    "linkusdt@trade", "maticusdt@trade", "atomusdt@trade",
    "1000pepeusdt@trade", "wilusdt@trade",
]


SYMBOL_MAP = {s.split("@")[0].upper(): s for s in STREAMS}


class BinanceFeed(PriceFeed):
    def __init__(self, on_tick=None):
        super().__init__("binance", on_tick)
        self.ws_url = "wss://stream.binance.com:9443/stream"
        self.session: Optional[aiohttp.ClientSession] = None

    async def connect(self):
        self.session = aiohttp.ClientSession()
        streams = [s.split("@")[0] for s in STREAMS]
        self.logger.info(f"Connecting to Binance: {len(streams)} streams")
        subscribe_msg = {
            "method": "SUBSCRIBE",
            "params": streams,
            "id": 1,
        }
        async with self.session.ws_connect(self.ws_url) as ws:
            await ws.send_json(subscribe_msg)
            resp = await ws.receive()
            self.logger.info(f"Binance subscribed: {resp.data[:100]}")
            await self._listen(ws)

    async def _listen(self, ws):
        async for msg in ws:
            if msg.type == aiohttp.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    stream = data.get("stream", "")
                    trade = data.get("data", {})

                    symbol = trade.get("s", "")
                    price = float(trade.get("p", 0))
                    qty = float(trade.get("q", 0))
                    vol_24h = float(trade.get("v", 0)) if "v" in trade else qty * 100
                    side = "buy" if trade.get("m") is False else "sell"

                    ticker = CEXTicker(
                        exchange="binance",
                        symbol=symbol,
                        price=price,
                        volume_24h=vol_24h * price,
                        bid=price * 0.9999,
                        ask=price * 1.0001,
                    )
                    await self.emit_tick(ticker)

                except (json.JSONDecodeError, KeyError, ValueError):
                    continue
            elif msg.type == aiohttp.WSMsgType.CLOSED:
                break
            elif msg.type == aiohttp.WSMsgType.ERROR:
                break

    async def stop(self):
        await super().stop()
        if self.session:
            await self.session.close()
