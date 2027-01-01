#!/usr/bin/env bash
# Start the FastAPI backend (macOS / Linux). Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")/../backend"
if [ -x ../.venv/bin/python ]; then
  PYTHON=../.venv/bin/python
elif [ -x .venv/bin/python ]; then
  PYTHON=.venv/bin/python
else
  echo "No virtual environment found. Create one first:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r backend/requirements.txt" >&2
  exit 1
fi
exec "$PYTHON" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
