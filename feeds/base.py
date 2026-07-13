import asyncio
from abc import ABC, abstractmethod
from typing import Callable, Optional

from core.logger import setup_logger
from core.types import CEXTicker


class PriceFeed(ABC):
    def __init__(self, name: str, on_tick: Optional[Callable] = None):
        self.name = name
        self.on_tick = on_tick
        self.logger = setup_logger(f"feed.{name}")
        self._running = False
        self._tick_count = 0
        self.latest_prices: dict[str, float] = {}

    @abstractmethod
    async def connect(self):
        ...

    @abstractmethod
    async def listen(self):
        ...

    async def start(self):
        self._running = True
        while self._running:
            try:
                await self.connect()
                await self.listen()
            except Exception as e:
                self.logger.error(f"Feed error: {e}, reconnecting in 5s")
                await asyncio.sleep(5)

    async def stop(self):
        self._running = False

    async def emit_tick(self, ticker: CEXTicker):
        self._tick_count += 1
        self.latest_prices[ticker.symbol] = ticker.price
        if self.on_tick:
            await self.on_tick(ticker)
