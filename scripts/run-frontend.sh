#!/usr/bin/env bash
# Start the Next.js frontend in dev mode (macOS / Linux).
set -euo pipefail
cd "$(dirname "$0")/../frontend"
if [ ! -d node_modules ]; then
  npm install
fi
exec npm run dev
