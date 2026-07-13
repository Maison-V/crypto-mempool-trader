"""
Run: streamlit run dashboard/app.py
Requires the main engine to be running for live data feed.
"""
"""
Run: streamlit run dashboard/app.py
Auto-refreshes every 3 seconds to pick up new data from the engine.
"""
import json
import os
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="APEX Celestial - MemPool Trader",
    page_icon="\U0001F40B",
    layout="wide",
)

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def load_json(path: Path, max_age=5):
    if path.exists():
        age = time.time() - path.stat().st_mtime
        if age < max_age:
            with open(path) as f:
                return json.load(f)
    return {}


signals = load_json(DATA_DIR / "live_signals.json", 10)
if isinstance(signals, dict):
    signals = []
prices = load_json(DATA_DIR / "live_prices.json", 10)

st.title("\U0001F40B APEX Celestial - MemPool Trader")
st.caption("Real-time on-chain whale watching, CEX price feeds, and trading signals")

col1, col2, col3, col4 = st.columns(4)

with col1:
    if signals:
        recent = signals[0] if isinstance(signals, list) else {}
        st.metric("Last Signal", recent.get("type", "-"),
                  delta=f"{recent.get('confidence', 0):.0%}" if recent.get("confidence") else None)
    else:
        st.metric("Last Signal", "Waiting...")

with col2:
    eth_price = prices.get("ETHUSDT", 0)
    st.metric("ETH/USD", f"${eth_price:,.2f}" if eth_price else "Waiting...")

with col3:
    btc_price = prices.get("BTCUSDT", 0)
    st.metric("BTC/USD", f"${btc_price:,.0f}" if btc_price else "Waiting...")

with col4:
    sol_price = prices.get("SOLUSDT", 0)
    st.metric("SOL/USD", f"${sol_price:.2f}" if sol_price else "Waiting...")

tab1, tab2, tab3 = st.tabs(["Signals", "Prices", "Settings"])

with tab1:
    st.subheader("Recent Signals")
    if signals:
        df = pd.DataFrame(signals if isinstance(signals, list) else [])
        cols = ["created_at", "type", "symbol", "side", "confidence", "value_usd", "reason"]
        cols = [c for c in cols if c in df.columns]
        st.dataframe(df[cols].head(50), use_container_width=True)
    else:
        st.info("No signals yet. Waiting for data...")

    st.subheader("Signal Distribution")
    if signals and isinstance(signals, list):
        df = pd.DataFrame(signals)
        if "type" in df.columns and not df.empty:
            counts = df["type"].value_counts()
            fig = go.Figure(data=[go.Pie(labels=counts.index, values=counts.values)])
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("Live Prices")
    if prices:
        df = pd.DataFrame(
            [{"Symbol": k, "Price": v} for k, v in prices.items()]
        ).sort_values("Symbol")
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No price data yet. Waiting for Binance feed...")

with tab3:
    st.subheader("System Status")
    st.json({
        "signals_received": len(signals) if isinstance(signals, list) else 0,
        "prices_tracked": len(prices),
        "last_update": datetime.now().strftime("%H:%M:%S"),
    })

    st.subheader("Alert Configuration")
    st.info("Configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env")

    st.subheader("Chain Status")
    chains = {
        "Ethereum": os.getenv("ETH_RPC_URL", "not configured")[:35] + "..." if os.getenv("ETH_RPC_URL") else "not configured",
        "Solana": "api.mainnet-beta.solana.com",
        "BSC": os.getenv("BSC_RPC_URL", "not configured")[:35] + "..." if os.getenv("BSC_RPC_URL") else "not configured",
    }
    for chain, url in chains.items():
        st.text(f"{chain}: {url}")

st.caption("Auto-refreshes every 3 seconds")
time.sleep(3)
st.rerun()
