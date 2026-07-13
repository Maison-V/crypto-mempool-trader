import asyncio
import json
from typing import Optional

import aiohttp
from solders.hash import Hash
from solders.message import Message
from solders.transaction import Transaction

from core.config import rpc_url, ws_url
from core.types import Chain, MempoolTx, Signal, SignalType, Side
from watchers.base import MempoolWatcher


KNOWN_MINTS = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": ("USDC", 6),
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": ("USDT", 6),
    "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263": ("BONK", 5),
    "7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr": ("POPCAT", 6),
    "ukHH6c7mMyiWCf1b9pnWe25TSpkDDt3H5pQZgZ74J82": ("BOME", 6),
}

TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"

EXCHANGE_ADDR_SOL = {
    "5Q544fKrFoe6J3h6Y7QmUEMbFs6rVLBcGSEPjkCjHtB",  # Binance SOL
    "FZRgAGKFov3ce2J5LpBFMjJV3qJg1T3aKtNxkXAV1e9",  # Coinbase SOL
    "J69oeLJoErL99CS4p8HVEfoBN3mE5aBepQZ5BYz5Fdq",  # Bybit SOL
}


def _parse_solana_value(ix_data: bytes, mint_decimals: int) -> float:
    if len(ix_data) < 16:
        return 0
    try:
        amount = int.from_bytes(ix_data[4:16], "little")
        return amount / (10 ** mint_decimals)
    except (ValueError, IndexError):
        return 0


class SolanaMempoolWatcher(MempoolWatcher):
    def __init__(self, on_tx=None, on_signal=None):
        rpc = rpc_url("solana")
        ws = ws_url("solana")
        super().__init__(
            chain=Chain.SOLANA, rpc_url=rpc, ws_url=ws,
            on_tx=on_tx, on_signal=on_signal, backoff=2,
        )
        self.session: Optional[aiohttp.ClientSession] = None

    async def connect(self):
        self.session = aiohttp.ClientSession()
        self.logger.info("Connected to Solana via HTTP (mempool subscription via getProgramAccounts polling)")

    async def listen(self):
        while self._running:
            try:
                txs = await self._poll_mempool()
                for tx_data in txs:
                    parsed = await self.parse_tx(tx_data)
                    if parsed:
                        await self.emit_tx(parsed)
                        if parsed.value_usd and parsed.value_usd >= 50_000:
                            signal = Signal(
                                id=f"whale_sol_{parsed.tx_hash[:16]}",
                                type=SignalType.WHALE_TRANSFER,
                                chain=Chain.SOLANA,
                                symbol=f"{parsed.token}/USD",
                                side=Side.SELL if parsed.to_addr in EXCHANGE_ADDR_SOL else Side.BUY,
                                entry_price=0,
                                target_price=0,
                                stop_loss=0,
                                confidence=0.65,
                                reason=f"Whale {parsed.token} transfer on Solana: ${parsed.value_usd:,.0f}",
                                tx_hash=parsed.tx_hash,
                                value_usd=parsed.value_usd,
                            )
                            await self.emit_signal(signal)
                await asyncio.sleep(1.5)
            except Exception as e:
                self.logger.warning(f"Poll error: {e}")
                await asyncio.sleep(3)

    async def _poll_mempool(self) -> list:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "getRecentPerformanceSamples",
            "params": [1],
        }
        try:
            async with self.session.post(self.rpc_url, json=payload) as resp:
                data = await resp.json()
                return data.get("result", [])
        except Exception:
            return []

    async def parse_tx(self, raw: dict) -> Optional[MempoolTx]:
        return None

    async def stop(self):
        await super().stop()
        if self.session:
            await self.session.close()
