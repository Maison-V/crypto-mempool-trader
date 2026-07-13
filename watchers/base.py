import asyncio
from abc import ABC, abstractmethod
from typing import Callable, Optional

from core.logger import setup_logger
from core.types import Chain, MempoolTx, Signal


class MempoolWatcher(ABC):
    def __init__(
        self,
        chain: Chain,
        rpc_url: str,
        ws_url: str,
        on_tx: Optional[Callable] = None,
        on_signal: Optional[Callable] = None,
        backoff: int = 5,
    ):
        self.chain = chain
        self.rpc_url = rpc_url
        self.ws_url = ws_url
        self.on_tx = on_tx
        self.on_signal = on_signal
        self.backoff = backoff
        self.logger = setup_logger(f"watcher.{chain.value}")
        self._running = False
        self._tx_count = 0

    @abstractmethod
    async def connect(self):
        ...

    @abstractmethod
    async def listen(self):
        ...

    @abstractmethod
    async def parse_tx(self, raw: dict) -> Optional[MempoolTx]:
        ...

    async def start(self):
        self._running = True
        while self._running:
            try:
                await self.connect()
                await self.listen()
            except Exception as e:
                self.logger.error(f"Connection error: {e}, reconnecting in {self.backoff}s")
                await asyncio.sleep(self.backoff)

    async def stop(self):
        self._running = False

    async def emit_tx(self, tx: MempoolTx):
        self._tx_count += 1
        if self.on_tx:
            await self.on_tx(tx)

    async def emit_signal(self, signal: Signal):
        if self.on_signal:
            await self.on_signal(signal)
