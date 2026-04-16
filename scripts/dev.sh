#!/usr/bin/env bash
# Start (or restart) backend + frontend with auto-reload.
# Backend: uvicorn --reload on :8000
# Frontend: Vite dev server on :5173 (HMR)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_PORT="${FRONTEND_PORT:-5173}"

cleanup() {
  # Stop background jobs started from this script (backend + frontend).
  kill $(jobs -p) 2>/dev/null || true
  wait 2>/dev/null || true
}

trap cleanup EXIT INT TERM

echo "Stopping anything on :${BACKEND_PORT} and :${FRONTEND_PORT}..."
for p in "${BACKEND_PORT}" "${FRONTEND_PORT}"; do
  fuser -k "${p}/tcp" 2>/dev/null || true
done
sleep 0.3

echo "Starting backend (http://127.0.0.1:${BACKEND_PORT}) with --reload..."
poetry run uvicorn backend.main:app \
  --reload \
  --reload-dir "${ROOT}/backend" \
  --host 127.0.0.1 \
  --port "${BACKEND_PORT}" &

echo "Starting frontend (http://127.0.0.1:${FRONTEND_PORT})..."
(cd "${ROOT}/frontend" && npm run dev -- --port "${FRONTEND_PORT}") &

echo "Ready. Ctrl+C stops both."
wait
