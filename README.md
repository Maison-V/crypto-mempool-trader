# APEX Celestial - Crypto Market Monitoring System

Multi-chain mempool watcher + CEX price feeds + real-time signal engine.
Monitors Ethereum, Solana, BSC, Arbitrum, and Base for whale movements, large swaps, and price spikes.

## Dashboard

**Live at:** [crypto-mempool-trader.vercel.app](https://crypto-mempool-trader.vercel.app)

Vercel-deployed Next.js dashboard with real-time signal table, price feeds, chain distribution, and live/demo mode. Auto-deploys from GitHub `main` branch.

## Quick Start

```bash
# 1. Setup
cp .env.example .env
# Edit .env with your RPC URLs and API keys

# 2. Install
./run.sh install

# 3. Start engine
source venv/bin/activate
./run.sh engine

# 4. In another terminal, start dashboard
./run.sh dashboard
```

## Architecture

```
main.py                      # Entry point - orchestrates all components
├── watchers/               # Blockchain mempool monitors
│   ├── eth_mempool.py      # ETH, BSC, ARB, BASE (Web3.py + WebSocket)
│   ├── solana_mempool.py   # Solana (HTTP polling)
│   └── factory.py          # Creates watchers from config
├── feeds/
│   └── binance_feed.py     # Real-time CEX prices via WebSocket
├── signals/
│   └── engine.py           # Signal detection (whale, spike, DEX)
├── alerts/
│   └── notifier.py         # Telegram + webhook alerts
├── storage/
│   ├── db.py               # SQLite persistence
│   └── live_bridge.py      # JSON bridge for dashboard
└── web/                    # Next.js dashboard (Vercel-deployed)
    └── app/page.js         # React UI with signals, prices, chain stats
```

## Signal Types

| Signal | Description | Confidence |
|--------|-------------|-----------|
| Whale Transfer | $100K+ token move on-chain | 0.5-0.95 |
| Price Spike | >0.5% move in 30s on CEX | 0.2-0.9 |
| DEX Swap | Large swap on Uni/V3/Jupiter | 0.6-0.8 |
| Arbitrage | Cross-exchange price gaps | 0.4-0.7 |

## Requirements

- Python 3.10+
- RPC endpoints (Alchemy/QuickNode for EVM, Helius/public for Solana)
- (Optional) Telegram bot for mobile alerts
