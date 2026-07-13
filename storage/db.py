import asyncio
import json
from datetime import datetime
from typing import Optional

import aiosqlite

from core.logger import setup_logger
from core.types import Signal, Trade, MempoolTx


CREATE_SIGNALS = """
CREATE TABLE IF NOT EXISTS signals (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    chain TEXT,
    symbol TEXT,
    side TEXT NOT NULL,
    entry_price REAL,
    target_price REAL,
    stop_loss REAL,
    confidence REAL,
    reason TEXT,
    tx_hash TEXT,
    value_usd REAL,
    exchange TEXT,
    source TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP
)"""

CREATE_TRADES = """
CREATE TABLE IF NOT EXISTS trades (
    id TEXT PRIMARY KEY,
    signal_id TEXT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    entry_price REAL,
    quantity REAL,
    notional_usd REAL,
    exchange TEXT,
    status TEXT DEFAULT 'pending',
    exit_price REAL,
    pnl_usd REAL,
    pnl_pct REAL,
    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP
)"""

CREATE_TXS = """
CREATE TABLE IF NOT EXISTS mempool_txs (
    tx_hash TEXT,
    chain TEXT,
    from_addr TEXT,
    to_addr TEXT,
    value_usd REAL,
    token TEXT,
    gas_price_gwei REAL,
    seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed INTEGER DEFAULT 0,
    PRIMARY KEY (tx_hash, chain)
)"""


class Storage:
    def __init__(self, db_path: str = "data/trader.db"):
        self.db_path = db_path
        self.logger = setup_logger("storage")
        self._init = False

    async def init(self):
        import aiofiles
        import os
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
        self.db = await aiosqlite.connect(self.db_path)
        self.db.row_factory = aiosqlite.Row
        for stmt in [CREATE_SIGNALS, CREATE_TRADES, CREATE_TXS]:
            await self.db.execute(stmt)
        await self.db.commit()
        self._init = True
        self.logger.info(f"Database initialized: {self.db_path}")

    async def save_signal(self, signal: Signal):
        if not self._init:
            return
        try:
            await self.db.execute(
                """INSERT OR REPLACE INTO signals
                (id, type, chain, symbol, side, entry_price, target_price,
                 stop_loss, confidence, reason, tx_hash, value_usd, exchange, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    signal.id, signal.type.value, signal.chain.value if signal.chain else None,
                    signal.symbol, signal.side.value, signal.entry_price,
                    signal.target_price, signal.stop_loss, signal.confidence,
                    signal.reason, signal.tx_hash, signal.value_usd,
                    signal.exchange, signal.source,
                ),
            )
            await self.db.commit()
        except Exception as e:
            self.logger.error(f"Save signal failed: {e}")

    async def save_tx(self, tx: MempoolTx):
        if not self._init:
            return
        try:
            await self.db.execute(
                """INSERT OR REPLACE INTO mempool_txs
                (tx_hash, chain, from_addr, to_addr, value_usd, token, gas_price_gwei)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    tx.tx_hash, tx.chain.value, tx.from_addr, tx.to_addr,
                    tx.value_usd, tx.token, tx.gas_price_gwei,
                ),
            )
            await self.db.commit()
        except Exception as e:
            self.logger.error(f"Save tx failed: {e}")

    async def recent_signals(self, limit: int = 50) -> list[dict]:
        if not self._init:
            return []
        cur = await self.db.execute(
            "SELECT * FROM signals ORDER BY created_at DESC LIMIT ?", (limit,)
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def recent_trades(self, limit: int = 50) -> list[dict]:
        if not self._init:
            return []
        cur = await self.db.execute(
            "SELECT * FROM trades ORDER BY opened_at DESC LIMIT ?", (limit,)
        )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]

    async def close(self):
        if self._init:
            await self.db.close()
