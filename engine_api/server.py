"""
FastAPI server that exposes the engine's live data via REST + WebSocket.
Reads from live_bridge JSON files and SQLite.
"""
import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

DATA_DIR = Path("data")


def read_json(name: str) -> list | dict:
    path = DATA_DIR / name
    if path.exists():
        return json.loads(path.read_text())
    return {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    DATA_DIR.mkdir(exist_ok=True)
    yield


app = FastAPI(
    title="Mempool Engine API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── WebSocket clients for real-time push ──────────────────────────
ws_clients: set[WebSocket] = set()


async def broadcast(data: dict):
    dead = set()
    for ws in ws_clients:
        try:
            await ws.send_json(data)
        except Exception:
            dead.add(ws)
    ws_clients -= dead


# ── REST Endpoints ─────────────────────────────────────────────────


@app.get("/api/status")
def get_status():
    return {
        "status": "active",
        "mode": "live",
        "chains": ["ethereum", "solana", "bsc", "arbitrum", "base"],
        "cex_feeds": ["binance"],
        "version": "1.0.0",
        "uptime": datetime.utcnow().isoformat(),
    }


@app.get("/api/prices")
def get_prices():
    return read_json("live_prices.json") or {}


@app.get("/api/signals")
def get_signals(
    symbol: Optional[str] = Query(None),
    chain: Optional[str] = Query(None),
    type: Optional[str] = Query(None, alias="signal_type"),
    side: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0, le=100),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    signals = read_json("live_signals.json")
    if not isinstance(signals, list):
        return {"signals": [], "total": 0, "limit": limit, "offset": offset}

    filtered = signals
    if symbol:
        filtered = [s for s in filtered if symbol.upper() in s.get("symbol", "").upper()]
    if chain:
        filtered = [s for s in filtered if s.get("chain", "").lower() == chain.lower()]
    if type:
        filtered = [s for s in filtered if s.get("type", "").lower() == type.lower()]
    if side:
        filtered = [s for s in filtered if s.get("side", "").lower() == side.lower()]
    if min_confidence is not None:
        filtered = [s for s in filtered if (s.get("confidence") or 0) >= min_confidence]
    if search:
        q = search.lower()
        filtered = [
            s
            for s in filtered
            if q in s.get("symbol", "").lower()
            or q in s.get("reason", "").lower()
            or q in s.get("chain", "").lower()
        ]

    total = len(filtered)
    page = filtered[offset : offset + limit]
    return {"signals": page, "total": total, "limit": limit, "offset": offset}


@app.get("/api/signals/{signal_id}")
def get_signal(signal_id: str):
    signals = read_json("live_signals.json")
    if isinstance(signals, list):
        for s in signals:
            if s.get("id") == signal_id:
                return s
    return {"error": "not found"}


# ── WebSocket for real-time push ───────────────────────────────────


@app.websocket("/api/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    ws_clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        ws_clients.discard(ws)


# ── Background broadcaster watching live_bridge files ─────────────


async def file_watcher():
    """Poll the JSON files and broadcast changes over WebSocket."""
    seen_signals: set[str] = set()
    seen_prices_hash = ""

    while True:
        signals = read_json("live_signals.json")
        prices = read_json("live_prices.json")

        if isinstance(signals, list):
            for s in signals:
                sid = s.get("id", "")
                if sid and sid not in seen_signals:
                    seen_signals.add(sid)
                    await broadcast({"type": "new_signal", "data": s})

        prices_hash = json.dumps(prices, sort_keys=True)
        if prices and prices_hash != seen_prices_hash:
            seen_prices_hash = prices_hash
            await broadcast({"type": "price_update", "data": prices})

        await asyncio.sleep(1)


# ── Entry point ────────────────────────────────────────────────────


def start_api(host: str = "0.0.0.0", port: int = 8765):
    import uvicorn
    config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="info",
        lifespan="on",
        loop="asyncio",
    )
    server = uvicorn.Server(config)
    return server


def run_async():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765, log_level="info")
