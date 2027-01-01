#!/usr/bin/env bash
# Start backend and frontend together (macOS / Linux); Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/run-backend.sh &
BACKEND_PID=$!
trap 'kill "$BACKEND_PID"' EXIT INT TERM
echo "Backend:  http://127.0.0.1:8000"
echo "Frontend: http://127.0.0.1:3000"
./scripts/run-frontend.sh
