from typing import Callable, Optional

from core.config import config
from core.types import Chain
from watchers.eth_mempool import EthMempoolWatcher
from watchers.solana_mempool import SolanaMempoolWatcher


def create_watchers(
    on_tx: Optional[Callable] = None,
    on_signal: Optional[Callable] = None,
) -> list:
    watchers = []
    chain_cfg = config.get("chains", {})

    if chain_cfg.get("ethereum", {}).get("enabled", True):
        watchers.append(EthMempoolWatcher(Chain.ETHEREUM, on_tx, on_signal))

    if chain_cfg.get("bsc", {}).get("enabled", True):
        watchers.append(EthMempoolWatcher(Chain.BSC, on_tx, on_signal))

    if chain_cfg.get("arbitrum", {}).get("enabled", True):
        watchers.append(EthMempoolWatcher(Chain.ARBITRUM, on_tx, on_signal))

    if chain_cfg.get("base", {}).get("enabled", True):
        watchers.append(EthMempoolWatcher(Chain.BASE, on_tx, on_signal))

    if chain_cfg.get("solana", {}).get("enabled", True):
        watchers.append(SolanaMempoolWatcher(on_tx, on_signal))

    return watchers
