# 04 — ESG & Inference Backend Recovery Report

**Commits:** `3ee16c7` (`fix(reliability): restore backend and external API failure handling`)

---

## 1. Live Production Render Endpoint Investigation (Honest Cloud Status)

- **Reported URL:** `https://carbonos-inference.onrender.com`
- **Read-Only Live Probe (2026-12-08):**
  - `curl -sS -i --max-time 15 https://carbonos-inference.onrender.com/healthz` → **`curl: (28) Operation timed out after 15004 milliseconds with 0 bytes received`**
  - `curl -sS -i --max-time 15 https://carbonos-inference.onrender.com/` → **`curl: (28) Operation timed out after 15003 milliseconds with 0 bytes received`**
- **Root Cause & Cloud Blocker:** The hosted Render service is currently unresponsive/suspended/cold-timed-out beyond 15 seconds. No Render API credentials, Vercel production environment access, or deployment authorization exist in this workspace, and Phase 01B explicitly prohibits modifying production infrastructure without authorization. **Cloud production recovery is therefore documented honestly as an infrastructure deployment blocker requiring operator action in Render/Vercel.**

---

## 2. Backend Service Hardening Implemented & Verified Locally

Both FastAPI entrypoints (`inference/esg_app.py` and `inference/main.py`) were hardened for reliable deployment, observability, and fail-closed readiness:

| Capability | `inference/esg_app.py` (Standalone ESG) | `inference/main.py` (Full Inference) |
|---|---|---|
| **Liveness Probe** | `GET /healthz` → `200 {"status": "ok", "service": "carbonos-esg"}` | `GET /health` & `GET /healthz` → `200 {"status": "ok", "service": "carbonos-inference"}` |
| **Readiness Probe (Real Checks)** | `GET /readyz` executes `SELECT 1` on ESG DB + checks writable `UPLOADS_DIR` → returns `200 {"status": "ready", "checks": {...}}` or `503 {"status": "unavailable", "checks": {...}}` (never leaks credentials/stack traces) | `GET /readyz` executes `SELECT 1` on both `carbon_monitoring` and `esg_rag` DB engines → returns `200` or `503` without leaking internals |
| **Request Correlation & Structured Logging** | Middleware propagates/generates `X-Request-Id`, emits structured JSON (`service`, `request_id`, `method`, `path`, `status`, `latency_ms`), never logs tokens/bodies/document contents | Added matching `X-Request-Id` correlation, structured JSON request logging, and unhandled-exception `500` masking with `request_id` |
| **Security Headers** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Cache-Control: no-store` | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Strict-Transport-Security` |

### Local Verification (`tests/test_esg_health_readiness.py`)
- `test_healthz_returns_ok_with_request_id_and_security_headers`: **PASS**
- `test_readyz_checks_real_database_and_storage`: **PASS** (verified against Alembic `0001..0013` migrated SQLite)
- `test_readyz_returns_503_when_database_fails_without_leaking_internals`: **PASS** (simulated DB exception containing `SECRET_DB_PASSWORD_SHOULD_NOT_LEAK` returned `503` with zero secret leakage)

---

## 3. Production Recovery Runbook for Deployment Operator

1. Confirm Render service plan (avoid free-tier 15-minute spin-down for enterprise SLA) and configure health check path to `/readyz`.
2. Provision managed PostgreSQL (`DATABASE_URL=postgresql+psycopg2://...`), run `alembic upgrade head` in `inference/` (ESG) and `inference/carbon_migrations` (Carbon).
3. Configure mandatory production env vars validated by `esg_app.validate_config()`: `ESG_ENV=production`, `ESG_AUTH_JWKS_URL`, `ESG_AUTH_ISSUER`, `ESG_AUTH_AUDIENCE`, `ALLOWED_ORIGINS=https://carbon-os-beta.vercel.app`, `ESG_ACCESS_MODE=protected`.
4. Set `NEXT_PUBLIC_FASTAPI_API_URL` in Vercel to the healthy HTTPS backend URL and verify `GET /readyz` returns `200` before routing production traffic.
