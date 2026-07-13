#!/bin/bash
set -e

echo "APEX Celestial - MemPool Trader"
echo "================================"
echo ""

case "${1:-help}" in
    engine)
        echo "Starting main engine..."
        python3 main.py
        ;;
    dashboard)
        echo "Starting Streamlit dashboard..."
        streamlit run dashboard/app.py
        ;;
    install)
        echo "Installing dependencies..."
        python3 -m venv venv
        source venv/bin/activate
        pip install -r requirements.txt
        echo "Done. Run 'source venv/bin/activate' then use ./run.sh engine"
        ;;
    help|*)
        echo "Usage: ./run.sh [command]"
        echo ""
        echo "Commands:"
        echo "  engine      Start the main mempool watcher + signal engine"
        echo "  dashboard   Start the Streamlit dashboard UI"
        echo "  install     Set up Python venv and install dependencies"
        echo ""
        echo "Prerequisites:"
        echo "  1. Copy .env.example to .env and fill in your RPC URLs"
        echo "  2. Get RPC URLs from Alchemy (ETH/BSC/ARB/BASE) or Helius (SOL)"
        echo "  3. (Optional) Set up Telegram bot for alerts"
        ;;
esac
