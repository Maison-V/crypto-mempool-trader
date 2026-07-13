import asyncio
import json
from typing import Optional

import websockets
from web3 import Web3
from web3.exceptions import TransactionNotFound

from core.config import rpc_url, ws_url
from core.types import Chain, MempoolTx, Signal, SignalType, Side
from watchers.base import MempoolWatcher


TOKEN_DECIMALS = {
    "USDT": 6, "USDC": 6, "USDC.e": 6,
    "BTC": 8, "ETH": 18, "SOL": 9, "BNB": 18,
    "ARB": 18, "DAI": 18, "LINK": 18, "UNI": 18,
}

STABLE_ADDR = {
    "0xdAC17F958D2ee523a2206206994597C13D831ec7": ("USDT", 6),
    "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48": ("USDC", 6),
    "0x6B175474E89094C44Da98b954EedeAC495271d0F": ("DAI", 18),
}

WETH_ADDR = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"


def _estimate_token_value(w3: Web3, tx: dict) -> Optional[tuple[str, float]]:
    if not tx.get("input") or tx["input"] == "0x":
        val_eth = w3.from_wei(tx.get("value", 0), "ether")
        if float(val_eth) > 0.1:
            return ("ETH", float(val_eth))
        return None

    input_data = tx["input"]
    to_addr = tx.get("to", "").lower()

    if to_addr in STABLE_ADDR:
        token, decimals = STABLE_ADDR[to_addr]
        if len(input_data) >= 138:
            try:
                val = int(input_data[2:74], 16) / (10 ** decimals)
                if val > 1000:
                    return (token, val)
            except ValueError:
                pass

    if to_addr == WETH_ADDR.lower():
        val_eth = w3.from_wei(tx.get("value", 0), "ether")
        if float(val_eth) > 0.5:
            return ("ETH", float(val_eth))

    return None


class EthMempoolWatcher(MempoolWatcher):
    def __init__(self, chain: Chain, on_tx=None, on_signal=None):
        rpc = rpc_url(chain.value)
        ws = ws_url(chain.value)
        super().__init__(
            chain=chain, rpc_url=rpc, ws_url=ws,
            on_tx=on_tx, on_signal=on_signal,
            backoff=5,
        )
        self.w3 = Web3(Web3.HTTPProvider(rpc))
        self.pending_txs = {}

    async def connect(self):
        self.logger.info(f"Connecting to {self.chain.value} mempool via {self.ws_url}")
        self.ws = await websockets.connect(self.ws_url, max_size=10 * 1024 * 1024)
        sub = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_subscribe",
            "params": ["newPendingTransactions", {"fullTransactions": True}],
        })
        await self.ws.send(sub)
        resp = await self.ws.recv()
        self.logger.info(f"Subscribed: {resp[:100]}")

    async def listen(self):
        async for msg in self.ws:
            try:
                data = json.loads(msg)
                params = data.get("params", {})
                result = params.get("result", {})
                tx_hash = result if isinstance(result, str) else result.get("hash")

                if not tx_hash:
                    continue

                if isinstance(result, dict) and result.get("hash"):
                    tx = result
                else:
                    try:
                        tx = self.w3.eth.get_transaction(tx_hash)
                    except TransactionNotFound:
                        continue

                parsed = await self.parse_tx(tx)
                if parsed:
                    await self.emit_tx(parsed)

                    if parsed.value_usd and parsed.value_usd >= 100_000:
                        signal = Signal(
                            id=f"whale_{self.chain.value}_{tx_hash[:16]}",
                            type=SignalType.WHALE_TRANSFER,
                            chain=self.chain,
                            symbol=f"{parsed.token}/USD",
                            side=Side.SELL if parsed.to_addr in EXCHANGE_ADDR else Side.BUY,
                            entry_price=0,
                            target_price=0,
                            stop_loss=0,
                            confidence=0.7,
                            reason=f"Whale {parsed.token} transfer: ${parsed.value_usd:,.0f}",
                            tx_hash=tx_hash,
                            value_usd=parsed.value_usd,
                        )
                        await self.emit_signal(signal)

            except json.JSONDecodeError:
                continue
            except Exception as e:
                self.logger.warning(f"Parse error: {e}")

    async def parse_tx(self, tx: dict) -> Optional[MempoolTx]:
        try:
            tx_hash = tx.get("hash", "")
            from_addr = tx.get("from", "")
            to_addr = tx.get("to", "")
            value = int(tx.get("value", 0))

            if to_addr is None:
                return None

            result = _estimate_token_value(self.w3, tx)
            if result:
                token, val = result
                return MempoolTx(
                    tx_hash=tx_hash,
                    chain=self.chain,
                    from_addr=from_addr,
                    to_addr=to_addr,
                    value_usd=val,
                    token=token,
                    gas_price_gwei=float(tx.get("gasPrice", 0)) / 1e9 if tx.get("gasPrice") else None,
                    gas_limit=int(tx.get("gas", 0)) if tx.get("gas") else None,
                )
            elif value > 0:
                val_eth = float(self.w3.from_wei(value, "ether"))
                if val_eth >= 0.5:
                    return MempoolTx(
                        tx_hash=tx_hash,
                        chain=self.chain,
                        from_addr=from_addr,
                        to_addr=to_addr,
                        value_usd=val_eth * 2000,
                        token="ETH",
                        gas_price_gwei=float(tx.get("gasPrice", 0)) / 1e9 if tx.get("gasPrice") else None,
                    )
        except Exception as e:
            self.logger.debug(f"Parse failed for tx: {e}")
        return None


EXCHANGE_ADDR = {
    "0x28C6c06298d514Db089934071355E5743bf21d60",  # Binance
    "0x71660c4005BA85c37ccec55d0C4493E66Fe775d3",  # Coinbase
    "0x3f5CE5FBFe3E9af3971dD833D26bA9b5C936f0bE",  # Binance 2
    "0xdAC17F958D2ee523a2206206994597C13D831ec7",  # Tether treasury
}
