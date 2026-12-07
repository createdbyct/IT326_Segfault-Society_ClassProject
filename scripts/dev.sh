#!/bin/bash
# Starts backend (FastAPI :2626) and frontend (Vite :5173). Ctrl+C stops both.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if ! command -v uv >/dev/null 2>&1 || [ ! -d "$ROOT/backend/.venv" ] || [ ! -d "$ROOT/frontend/node_modules" ]; then
  echo "Looks like setup hasn't been run yet. Run ./rmc-start.sh setup first."
  exit 1
fi

# Start both servers and keep their process IDs
(cd "$ROOT/backend" && exec uv run python run.py) &   # uv run also picks up any new packages from uv.lock
BACKEND=$!
(cd "$ROOT/frontend" && exec npm run dev) &
FRONTEND=$!

# Ctrl+C stops both, then waits until they've fully exited,
# so the rmc-start menu doesn't come back while they're still printing shutdown messages.
# Only these two are stopped, never the terminal or the menu.
stop() {
  trap - INT TERM EXIT
  kill "$BACKEND" "$FRONTEND" 2>/dev/null
  for _ in $(seq 1 100); do   # up to 20 seconds
    kill -0 "$BACKEND" 2>/dev/null || kill -0 "$FRONTEND" 2>/dev/null || return 0
    sleep 0.2
  done
  kill -9 "$BACKEND" "$FRONTEND" 2>/dev/null   # still running after 20 seconds: force it
}
trap 'stop; exit 0' INT TERM
trap stop EXIT
wait
