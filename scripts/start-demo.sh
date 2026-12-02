#!/usr/bin/env bash
# Start everything a demo needs, with one command: the API, a production build of the
# interface, and optionally the HTTPS server for phones on the local network. Ctrl+C stops it all.
#
# Usage: scripts/start-demo.sh [--lan] [--no-build]
#   --lan       also serve the interface to phones on the same Wi-Fi (pnpm preview:lan)
#   --no-build  reuse the last build of the interface (faster when nothing changed)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LAN=false
BUILD=true
for arg in "$@"; do
  case "$arg" in
    --lan) LAN=true ;;
    --no-build) BUILD=false ;;
    *) echo "Unknown option: $arg (use --lan or --no-build)"; exit 2 ;;
  esac
done

LOGS="$(mktemp -d -t mezzanine-demo)"
PIDS=()

# A service is a tree of processes (pnpm starts node, which starts the server): stop it whole
kill_tree() {
  local child
  for child in $(pgrep -P "$1" 2>/dev/null); do
    kill_tree "$child"
  done
  kill "$1" 2>/dev/null || true
}

stop() {
  local code="${1:-$?}"
  trap - INT TERM EXIT
  echo
  echo "Stopping Mezzanine..."
  for pid in "${PIDS[@]}"; do
    kill_tree "$pid"
  done
  wait 2>/dev/null || true
  echo "Stopped. Logs are in $LOGS"
  exit "$code"
}
trap 'stop 0' INT TERM
trap stop EXIT

fail() {
  echo "ERROR: $1"
  [ -n "${2:-}" ] && [ -f "$2" ] && { echo "--- last lines of $2 ---"; tail -20 "$2"; }
  exit 1
}

# Wait until a URL answers, up to a number of seconds
wait_for() {
  local url="$1" seconds="$2" log="$3" curl_opts="${4:-}"
  for _ in $(seq 1 "$seconds"); do
    # shellcheck disable=SC2086
    curl -s $curl_opts -o /dev/null "$url" && return 0
    sleep 1
  done
  fail "nothing answered at $url after $seconds s" "$log"
}

echo "==> Checking the setup"
[ -x "$ROOT/.venv/bin/uvicorn" ] || fail "no Python environment: run python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'"
[ -f "$ROOT/data/soundfonts/GeneralUser-GS.sf2" ] || fail "data not downloaded: run .venv/bin/python scripts/download_data.py"
for port in 8000 3000; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    fail "port $port is already in use: stop whatever is running there (lsof -nP -iTCP:$port)"
  fi
done
if [ ! -d "$ROOT/web/node_modules" ]; then
  echo "    Installing the interface's dependencies..."
  (cd "$ROOT/web" && pnpm install --frozen-lockfile) > "$LOGS/install.log" 2>&1 || fail "pnpm install failed" "$LOGS/install.log"
fi

echo "==> Starting the API (trains the models: about 15 s, a minute the very first time)"
(cd "$ROOT" && exec .venv/bin/uvicorn mezzanine.api.app:app --port 8000) > "$LOGS/api.log" 2>&1 &
PIDS+=($!)

if $BUILD; then
  echo "==> Building the interface"
  (cd "$ROOT/web" && pnpm build) > "$LOGS/build.log" 2>&1 || fail "the build failed" "$LOGS/build.log"
fi
[ -f "$ROOT/web/.output/server/index.mjs" ] || fail "no build of the interface: run without --no-build"

wait_for "http://localhost:8000/config" 120 "$LOGS/api.log"
echo "    API ready"

echo "==> Starting the interface"
(cd "$ROOT/web" && exec pnpm preview) > "$LOGS/web.log" 2>&1 &
PIDS+=($!)
wait_for "http://localhost:3000/api/config" 60 "$LOGS/web.log"
echo "    Interface ready"

if $LAN; then
  echo "==> Starting the server for phones on the local network"
  (cd "$ROOT/web" && exec pnpm preview:lan) > "$LOGS/lan.log" 2>&1 &
  PIDS+=($!)
  wait_for "https://localhost:3443/api/config" 30 "$LOGS/lan.log" "-k"
  LAN_URL="$(grep -o 'https://[0-9.]*:3443' "$LOGS/lan.log" | head -1)"
fi

echo
echo "Mezzanine is running."
echo "  Open in Chrome:  http://localhost:3000"
$LAN && echo "  Phones (same Wi-Fi, accept the certificate once):  ${LAN_URL:-see $LOGS/lan.log}"
echo "  Logs:            $LOGS"
echo "Press Ctrl+C to stop everything."

if [ "$(uname)" = "Darwin" ] && [ -d "/Applications/Google Chrome.app" ]; then
  open -a "Google Chrome" "http://localhost:3000"
fi

# Keep running until Ctrl+C, or until a service stops on its own
while true; do
  for pid in "${PIDS[@]}"; do
    kill -0 "$pid" 2>/dev/null || fail "a service stopped unexpectedly; see the logs in $LOGS"
  done
  sleep 2
done
