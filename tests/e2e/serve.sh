#!/usr/bin/env bash
# Browser tests against a production build with the test sign-in hook, on ports 3100 (web) and 8100 (API).
# Faster and closer to a real deployment than the development server:
#   tests/e2e/serve.sh &   then   BASE_URL=http://127.0.0.1:3100 npx playwright test
# E2E_DATABASE_URL chooses another database, for example an empty one on PostgreSQL. It answers times with a zone; SQLite does not.
# The build goes to .next-e2e, so it never replaces the build that is used for a demonstration.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY="${ESG_PYTHON:-$PWD/.venv/bin/python}"; DATA="$(mktemp -d)"
trap 'kill 0' EXIT
service() { ( cd inference && exec env DATABASE_URL="${E2E_DATABASE_URL:-sqlite:///$DATA/e2e.sqlite3}" ESG_AUTH_JWT_SECRET=e2e-only-secret-not-for-production-0123456789 \
    ESG_ACCESS_MODE=isolated_demo ESG_DEMO_PREPARE_NEXT=true ESG_DEMO_SESSION_RATE_LIMIT=1000 ESG_RETAIN_SOURCE_DOCUMENTS=true ESG_UPLOADS_DIR="$DATA/uploads" \
    CHROMA_PERSIST_DIR="$DATA/index" GEMINI_API_KEY= HF_HUB_OFFLINE=1 TRANSFORMERS_NO_TF=1 USE_TF=0 \
    ALLOWED_ORIGINS=http://127.0.0.1:3100 "$PY" -m "$@" ) & }
service uvicorn esg_app:app --host 127.0.0.1 --port 8100 --timeout-keep-alive 75  # with the default of 5 s a kept connection is sometimes closed just as it is used again
service esg_rag.document_worker  # reads uploaded documents; it waits until the tables exist
ESG_NOTICE_TEST_FILE="$DATA/notices-test.jsonl" service esg_rag.meter_watch  # checks simulated meters by a timer where somebody switched that on
export NEXT_DIST_DIR=.next-e2e NEXT_PUBLIC_FASTAPI_API_URL=http://127.0.0.1:8100 NEXT_PUBLIC_E2E_TEST_HOOK=true NEXT_TELEMETRY_DISABLED=1
npx --no-install next build
npx --no-install next start -H 127.0.0.1 -p 3100
