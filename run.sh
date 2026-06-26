#!/usr/bin/env bash
# Civic Foresight — uv-powered setup and run
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v uv >/dev/null 2>&1; then
  echo "❌ uv not found. Install: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi

echo "▸ Syncing dependencies with uv…"
uv sync --quiet

MODE="${1:-cli}"

case "$MODE" in
  cli)
    echo "▸ Running CLI…"
    uv run python cli.py
    ;;
  api)
    echo "▸ Starting API on http://127.0.0.1:8000"
    uv run uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
    ;;
  ui)
    echo "▸ Starting Streamlit on http://127.0.0.1:8501"
    uv run streamlit run app/streamlit_app.py
    ;;
  *)
    echo "Usage: ./run.sh [cli|api|ui]"
    exit 1
    ;;
esac
