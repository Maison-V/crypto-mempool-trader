#!/bin/bash
set -e

echo "APEX Celestial - MemPool Trader"
echo "================================"
echo ""

case "${1:-help}" in
    engine)
        echo "Starting main engine + API server (port 8765)..."
        python3 main.py
        ;;
    dashboard)
        echo "Starting Streamlit dashboard..."
        streamlit run dashboard/app.py
        ;;
    api)
        echo "Starting API server only (port 8765)..."
        python3 -c "from engine_api.server import run_async; run_async()"
        ;;
    tunnel)
        echo "Starting ngrok tunnel to API server (port 8765)..."
        echo "Make sure the engine is running in another terminal."
        ngrok http 8765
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
        echo "  engine      Start engine + API server on port 8765"
        echo "  dashboard   Start Streamlit local dashboard"
        echo "  api         Start only the FastAPI server (port 8765)"
        echo "  tunnel      Expose API server via ngrok"
        echo "  install     Set up Python venv and install dependencies"
        echo ""
        echo "Data Pipeline (live data -> Vercel dashboard):"
        echo "  1. ./run.sh engine              # in terminal 1"
        echo "  2. ./run.sh tunnel              # in terminal 2 -> copy ngrok URL"
        echo "  3. vercel env add NEXT_PUBLIC_ENGINE_API_URL  # set to https://xxx.ngrok.io"
        echo "  4. vercel deploy --prod         # redeploy dashboard"
        echo ""
        echo "Prerequisites:"
        echo "  1. Copy .env.example to .env and fill in RPC URLs"
        echo "  2. Install ngrok: brew install ngrok"
        echo "  3. (Optional) Set up Telegram bot for alerts"
        ;;
esac
