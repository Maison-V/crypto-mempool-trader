import asyncio
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Callable, Optional

from core.logger import setup_logger
from core.types import CEXTicker, Chain, MempoolTx, Signal, SignalType, Side


class SignalEngine:
    def __init__(self, on_signal: Optional[Callable] = None):
        self.on_signal = on_signal
        self.logger = setup_logger("signals.engine")
        self.recent_txs: list[MempoolTx] = []
        self.recent_prices: dict[str, list[CEXTicker]] = defaultdict(list)
        self.max_history = 1000

    async def on_tx(self, tx: MempoolTx):
        self.recent_txs.append(tx)
        if len(self.recent_txs) > self.max_history:
            self.recent_txs = self.recent_txs[-self.max_history:]

    async def on_tick(self, ticker: CEXTicker):
        self.recent_prices[ticker.symbol].append(ticker)
        prices = self.recent_prices[ticker.symbol]
        if len(prices) > self.max_history:
            self.recent_prices[ticker.symbol] = prices[-self.max_history:]

        signal = await self._check_price_spike(ticker)
        if signal:
            await self._emit(signal)

    async def _check_price_spike(self, ticker: CEXTicker) -> Optional[Signal]:
        prices = self.recent_prices[ticker.symbol]
        if len(prices) < 10:
            return None

        recent = prices[-10:-1]
        avg_price = sum(t.price for t in recent) / len(recent)
        change_pct = ((ticker.price - avg_price) / avg_price) * 100

        if abs(change_pct) >= 0.5:
            side = Side.BUY if change_pct > 0 else Side.SELL
            confidence = min(abs(change_pct) / 3.0, 0.9)
            return Signal(
                id=f"spike_{ticker.symbol}_{int(datetime.utcnow().timestamp())}",
                type=SignalType.PRICE_SPIKE,
                chain=None,
                symbol=ticker.symbol,
                side=side,
                entry_price=ticker.price,
                target_price=ticker.price * (1.005 if side == Side.BUY else 0.995),
                stop_loss=ticker.price * (0.998 if side == Side.BUY else 1.002),
                confidence=confidence,
                reason=f"{ticker.symbol} {change_pct:+.2f}% in 30s on {ticker.exchange}",
                exchange=ticker.exchange,
            )
        return None

    async def check_whale_signal(self, tx: MempoolTx, price: float) -> Optional[Signal]:
        if tx.value_usd < 100_000:
            return None

        side = Side.SELL if "exchange" in tx.to_addr.lower() else Side.BUY
        symbol = f"{tx.token}/USD"
        current_price = self._get_price(symbol) or price

        confidence = min(0.5 + (tx.value_usd / 1_000_000) * 0.3, 0.95)

        return Signal(
            id=f"whale_{tx.chain.value}_{tx.tx_hash[:12]}",
            type=SignalType.WHALE_TRANSFER,
            chain=tx.chain,
            symbol=symbol,
            side=side,
            entry_price=current_price,
            target_price=current_price * (1.01 if side == Side.BUY else 0.99),
            stop_loss=current_price * (0.995 if side == Side.BUY else 1.005),
            confidence=confidence,
            reason=f"Whale move: ${tx.value_usd:,.0f} {tx.token} on {tx.chain.value}",
            tx_hash=tx.tx_hash,
            value_usd=tx.value_usd,
        )

    def _get_price(self, symbol: str) -> Optional[float]:
        prices = self.recent_prices.get(symbol, [])
        if prices:
            return prices[-1].price
        return None

    async def _emit(self, signal: Signal):
        self.logger.info(f"SIGNAL [{signal.type.value.upper()}] {signal.reason}")
        if self.on_signal:
            await self.on_signal(signal)
