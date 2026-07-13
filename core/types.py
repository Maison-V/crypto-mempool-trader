from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Chain(str, Enum):
    ETHEREUM = "ethereum"
    SOLANA = "solana"
    BSC = "bsc"
    ARBITRUM = "arbitrum"
    BASE = "base"


class SignalType(str, Enum):
    WHALE_TRANSFER = "whale_transfer"
    DEX_SWAP = "dex_swap"
    ARBITRAGE = "arbitrage"
    LIQUIDATION = "liquidation"
    LP_CHANGE = "lp_change"
    PRICE_SPIKE = "price_spike"


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass
class MempoolTx:
    tx_hash: str
    chain: Chain
    from_addr: str
    to_addr: str
    value_usd: float
    token: str
    gas_price_gwei: Optional[float] = None
    gas_limit: Optional[int] = None
    max_priority_fee: Optional[float] = None
    nonce: Optional[int] = None
    data: Optional[str] = None
    seen_at: datetime = field(default_factory=datetime.utcnow)
    confirmed: bool = False
    confirmation_time: Optional[datetime] = None


@dataclass
class CEXTicker:
    exchange: str
    symbol: str
    price: float
    volume_24h: float
    bid: float
    ask: float
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Signal:
    id: str
    type: SignalType
    chain: Optional[Chain]
    symbol: Optional[str]
    side: Side
    entry_price: float
    target_price: float
    stop_loss: float
    confidence: float  # 0.0 to 1.0
    reason: str
    tx_hash: Optional[str] = None
    value_usd: Optional[float] = None
    exchange: Optional[str] = None
    source: str = "mempool"
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


@dataclass
class Trade:
    id: str
    signal_id: str
    symbol: str
    side: Side
    entry_price: float
    quantity: float
    notional_usd: float
    exchange: str
    status: str = "pending"  # pending | open | closed | cancelled
    exit_price: Optional[float] = None
    pnl_usd: Optional[float] = None
    pnl_pct: Optional[float] = None
    opened_at: datetime = field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None
