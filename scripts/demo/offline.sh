#!/usr/bin/env bash
# Plan B: the whole demonstration on this computer, with no network.
#   scripts/demo/offline.sh          start (builds the web app first when the code has changed), stop with Ctrl+C
#   scripts/demo/offline.sh build    build only: do this while the network is still available
#   scripts/demo/offline.sh reset    remove every demonstration workspace and upload (the service must be stopped)
# The figures come from the same Python service as the hosted version. To put one open workspace back to its starting
# state during a demonstration, use "Reset demo data" in the workspace.
set -euo pipefail
cd "$(dirname "$0")/../.."
API_PORT="${DEMO_API_PORT:-8100}"; WEB_PORT="${DEMO_WEB_PORT:-3000}"
API="http://127.0.0.1:$API_PORT"; WEB="http://127.0.0.1:$WEB_PORT"
DATA="$PWD/.demo-offline"; PY="$PWD/.venv/bin/python"; STAMP=.next/offline-demo.stamp

say() { printf '%s\n' "$*"; }
busy() { "$PY" -c 'import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(s.connect_ex(("127.0.0.1",int(sys.argv[1]))))' "$1"; }
# The sources that the web build depends on; a change to any of them means a new build.
source_id() { { git ls-files -s src public next.config.mjs package-lock.json; git diff HEAD -- src public next.config.mjs; git ls-files -o --exclude-standard src | xargs -I{} cat "{}"; echo "$API"; } | shasum -a 256 | cut -c1-16; }

[ -x "$PY" ] || { say "Python environment missing: see README, 'Run it locally'."; exit 1; }
[ -d node_modules ] || { say "Run 'npm ci' first."; exit 1; }

if [ "${1:-}" = reset ]; then
  if busy "$API_PORT"; then say "Stop the running demonstration first (Ctrl+C in its window)."; exit 1; fi
  rm -rf "$DATA"; say "Demonstration data removed. The next start creates it again."; exit 0
fi

if [ "$(cat "$STAMP" 2>/dev/null || true)" != "$(source_id)" ]; then
  say "Building the web app for offline use."
  NEXT_PUBLIC_FASTAPI_API_URL="$API" NEXT_TELEMETRY_DISABLED=1 npx --no-install next build
  source_id > "$STAMP"
fi
[ "${1:-}" = build ] && { say "Ready. Start without a network: scripts/demo/offline.sh"; exit 0; }

for port in "$API_PORT" "$WEB_PORT"; do
  if busy "$port"; then say "Port $port is in use. Stop that program, or set DEMO_API_PORT and DEMO_WEB_PORT."; exit 1; fi
done

mkdir -p "$DATA"; chmod 700 "$DATA"
# Kept between starts, so a restarted service still accepts the session that is open in the browser.
[ -s "$DATA/session.key" ] || (umask 077; "$PY" -c 'import secrets; print(secrets.token_hex(32))' > "$DATA/session.key")

# Each service gets its own process group: the web server runs in a child process, which stayed behind on port 3000
# when only its parent was stopped, and the next start then failed.
set -m
pids=()
signal() { for p in "${pids[@]}"; do kill "-$1" -- "-$p" 2>/dev/null || true; done; }
stop() { trap - EXIT INT TERM; signal TERM; for _ in $(seq 20); do busy "$API_PORT" || busy "$WEB_PORT" || return 0; sleep 0.2; done; signal KILL; }
trap stop EXIT; trap 'exit 0' INT TERM

service() { ( cd inference && exec env DATABASE_URL="sqlite:///$DATA/esg.db" ESG_AUTH_JWT_SECRET="$(cat "$DATA/session.key")" \
    ESG_ACCESS_MODE=isolated_demo ESG_DEMO_PREPARE_NEXT=true ESG_DEMO_RUNTIME=offline_local ESG_GEO_LIVE=false ESG_DEMO_SESSION_RATE_LIMIT=120 \
    ESG_RETAIN_SOURCE_DOCUMENTS=true ESG_UPLOADS_DIR="$DATA/uploads" ESG_NOTICE_TEST_FILE="$DATA/notices.jsonl" CHROMA_PERSIST_DIR="$DATA/index" \
    GEMINI_API_KEY= HF_HUB_OFFLINE=1 TRANSFORMERS_NO_TF=1 USE_TF=0 ALLOWED_ORIGINS="$WEB,http://localhost:$WEB_PORT" \
    "$PY" -m "${@:2}" ) > "$DATA/$1.log" 2>&1 & pids+=($!); }
service api uvicorn esg_app:app --host 127.0.0.1 --port "$API_PORT" --timeout-keep-alive 75
NEXT_TELEMETRY_DISABLED=1 node node_modules/next/dist/bin/next start -H 127.0.0.1 -p "$WEB_PORT" > "$DATA/web.log" 2>&1 & pids+=($!)

ready() { "$PY" -c 'import sys,urllib.request as u; o=u.build_opener(u.ProxyHandler({})); sys.exit(o.open(sys.argv[1],timeout=2).status!=200)' "$1" 2>/dev/null; }
for url in "$API/readyz" "$WEB/"; do
  for _ in $(seq 60); do ready "$url" && continue 2; sleep 0.5; done
  say "Did not start: $url. Logs: $DATA/api.log and $DATA/web.log"; exit 1
done
service reader esg_rag.document_worker  # reads uploaded documents, in a process of its own
service watch esg_rag.meter_watch       # checks simulated meters by a timer, where a person switched that on; notices go to a file
say "Ready: $WEB/platform/esg"
say "Runs only on this computer. Stop with Ctrl+C. Logs: $DATA"
wait -n 2>/dev/null || wait
