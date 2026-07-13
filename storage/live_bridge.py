"""
Live data bridge between the engine and the Streamlit dashboard.
Writes signals and prices to JSON files that dashboard/app.py reads.
"""
import json
import os
from pathlib import Path

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def write_signals(signals: list[dict]):
    path = DATA_DIR / "live_signals.json"
    with open(path, "w") as f:
        json.dump(signals[-100:], f)


def write_prices(prices: dict[str, float]):
    path = DATA_DIR / "live_prices.json"
    with open(path, "w") as f:
        json.dump(prices, f)
