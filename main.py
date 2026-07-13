"""
APEX Celestial Crypto Market Monitoring System
===============================================
Multi-chain mempool watcher + CEX price feeds + signal engine.
"""

import asyncio
import json
import os
import signal
import sys
from datetime import datetime
from pathlib import Path

from core.config import config
from core.logger import setup_logger
from core.types import CEXTicker, MempoolTx, Signal
from feeds.binance_feed import BinanceFeed
from signals.engine import SignalEngine
from storage.db import Storage
from storage.live_bridge import write_signals, write_prices
from engine_api.server import start_api, file_watcher
from alerts.notifier import AlertNotifier
from watchers.factory import create_watchers

logger = setup_logger("main")

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


class MempoolTrader:
    def __init__(self):
        self.watchers = []
        self.feeds = []
        self.storage = Storage()
        self.alerts = AlertNotifier()
        self.signal_engine = SignalEngine(on_signal=self.on_signal)
        self._running = False
        self._signal_cache: list[dict] = []
        self._price_cache: dict[str, float] = {}

    async def on_tx(self, tx: MempoolTx):
        await self.storage.save_tx(tx)
        await self.signal_engine.on_tx(tx)
        logger.debug(f"TX {tx.chain.value} {tx.token} ${tx.value_usd:,.0f} {tx.tx_hash[:12]}")

    async def on_tick(self, ticker: CEXTicker):
        await self.signal_engine.on_tick(ticker)
        self._price_cache[ticker.symbol] = ticker.price
        if ticker.symbol in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
            logger.debug(f"PRICE {ticker.symbol} ${ticker.price:.2f}")

    async def on_signal(self, signal: Signal):
        await self.storage.save_signal(signal)
        await self.alerts.send_signal(signal)
        sd = {
            "id": signal.id,
            "type": signal.type.value,
            "chain": signal.chain.value if signal.chain else None,
            "symbol": signal.symbol,
            "side": signal.side.value,
            "entry_price": signal.entry_price,
            "target_price": signal.target_price,
            "stop_loss": signal.stop_loss,
            "confidence": signal.confidence,
            "reason": signal.reason,
            "value_usd": signal.value_usd,
            "created_at": signal.created_at.isoformat(),
        }
        self._signal_cache.append(sd)
        write_signals(self._signal_cache)
        logger.info(f"SIGNAL [{signal.type.value.upper()}] {signal.reason} "
                    f"| {signal.side.value} @ ${signal.entry_price:.4f}")

    async def start(self):
        self._running = True
        logger.info("=" * 60)
        logger.info("APEX Celestial MemPool Trader v1.0")
        logger.info("=" * 60)

        await self.storage.init()
        await self.alerts.start()

        self.watchers = create_watchers(on_tx=self.on_tx, on_signal=self.on_signal)
        logger.info(f"Starting {len(self.watchers)} chain watchers")

        if config.get("cex_feeds", {}).get("binance", {}).get("enabled", True):
            binance = BinanceFeed(on_tick=self.on_tick)
            self.feeds.append(binance)
            logger.info("Starting Binance price feed")

        tasks = []
        for w in self.watchers:
            tasks.append(asyncio.create_task(w.start(), name=f"watcher.{w.chain.value}"))
        for f in self.feeds:
            tasks.append(asyncio.create_task(f.start(), name=f"feed.{f.name}"))

        self._save_status()

        tasks.append(asyncio.create_task(self._bridge_loop(), name="bridge"))

        api_port = config.get("api", {}).get("port", 8765)
        api_server = start_api(port=api_port)
        tasks.append(asyncio.create_task(api_server.serve(), name="api"))
        tasks.append(asyncio.create_task(file_watcher(), name="ws_broadcaster"))
        logger.info(f"API server started on port {api_port}")

        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            logger.info("Shutting down...")
        finally:
            await self.stop()

    def _save_status(self):
        status = {
            "started_at": datetime.utcnow().isoformat(),
            "watchers": [w.chain.value for w in self.watchers],
            "feeds": [f.name for f in self.feeds],
        }
        with open(DATA_DIR / "status.json", "w") as f:
            json.dump(status, f)

    async def _bridge_loop(self):
        while self._running:
            write_prices(self._price_cache)
            await asyncio.sleep(2)

    async def stop(self):
        logger.info("Stopping all components...")
        for w in self.watchers:
            await w.stop()
        for f in self.feeds:
            await f.stop()
        await self.alerts.stop()
        await self.storage.close()
        logger.info("Shutdown complete")


def main():
    trader = MempoolTrader()

    def handle_sigint(sig, frame):
        logger.info("Received SIGINT")
        for task in asyncio.all_tasks():
            task.cancel()

    signal.signal(signal.SIGINT, handle_sigint)

    try:
        asyncio.run(trader.start())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
