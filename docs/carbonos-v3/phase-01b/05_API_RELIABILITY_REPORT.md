# 05 — API Reliability, Offline Resilience & External Integration Report

**Commits:** `3ee16c7` (`fix(reliability): restore backend and external API failure handling`) & `9c24ef2`

---

## 1. Centralized API Client & Connection State Machine (`src/lib/apiClient.js`)

Introduced a typed, reusable frontend API reliability layer (`tests/js/apiClient.test.mjs`: **5/5 passing**):

- **Explicit State Machine (`API_CONNECTION_STATES`):** `connecting`, `connected`, `auth_required`, `session_expired`, `service_unavailable`, `timeout`, `offline_demo_available`, `stale_cached`.
- **Environment-Aware URL Resolution (`resolveFastApiBaseUrl()`):** Reads `NEXT_PUBLIC_FASTAPI_API_URL` (or explicit `NEXT_PUBLIC_ENABLE_LIVE_BACKEND=true`). Returns `null` when unconfigured instead of blindly firing requests at `http://localhost:8000` in deployed builds.
- **Bounded Timeouts & Cancellation (`requestWithPolicy()`):** Uses `AbortController` with caller signal forwarding, default 5 s timeout, and strict retry policy (**at most 1 retry** on idempotent `GET`/`HEAD` `503`/`504`/network errors with backoff; **zero retries** on non-idempotent `POST` or `401`/`403` auth errors).
- **Single-Probe Health Gating (`probeBackendHealth()`):** Probes `/healthz` once (1.5 s timeout) before fanning out secondary dashboard requests.

---

## 2. `/carbon-monitoring` Zero-Console-Error Offline Behavior

- **Before Phase 01B (Phase 01A baseline):** Loading `/carbon-monitoring` with no local `:8000` backend fired **6 unguarded parallel `fetch` calls** to `http://localhost:8000/api/carbon/...`, producing **6 `ERR_CONNECTION_REFUSED` browser console errors**.
- **Root Cause:** `src/features/carbon-monitoring/constants/geoUtils.js` treated any `localhost`/`127.0.0.1` browser origin as having a live `:8000` backend, and `useCarbonMonitoringState.js` fanned out 6 fetches unconditionally on mount.
- **After Phase 01B (`3ee16c7` + Playwright verification `docs/carbonos-v3/phase-01b/logs/playwright-smoke-baseline.json`):**
  - `geoUtils.js` delegates to `resolveFastApiBaseUrl()`.
  - `useCarbonMonitoringState.js` exposes `backendConnectionState` and gates the 6 background fetches behind a single bounded `probeBackendHealth()` call.
  - Verified `/carbon-monitoring` browser console errors: **`6 → 0`**!
- **Client-Side Fake Hash Removal:** Removed client-generated random `sha256_hash` and `signature_scheme: "SHA256_ECDSA_SECP256K1"` from `useCarbonTelemetryData.js`, replacing them with `origin: "synthetic"`, `vvb_eligible: false`, `signature_scheme: "UNVERIFIED_CLIENT_ESTIMATE"`.

---

## 3. `/platform/esg` Offline & Recovery Experience

- Preserves zero silent fallback to demo data when `NEXT_PUBLIC_FASTAPI_API_URL` is configured (`tests/js/esgAuth.test.mjs` verifies `401/403/429/503/network` failures reject cleanly).
- `DisconnectedWorkspacePanel` (`src/views/platform/esg/DemoSessionControls.jsx`) presents clear recovery actions (`Retry remote connection`, user-triggered `Launch Isolated Demo Workspace`, and `Sign in with SSO` when OIDC is configured) with explicit watermark notices.
- `TopBar.jsx` reflects true session state (`GS / Signed Out / Guest Session` when disconnected; `Demo Sandbox` / `Authenticated Session` when active).

---

## 4. Satellite STAC Test Separation & Live Connectivity Check

Refactored `tests/test_dmrv_satellite.py` into two clean suites:
1. **`TestDMRVSatelliteOfflineAndMockContract` (CI default, zero internet dependency):**
   - Tests `DMRV_FORCE_SIMULATION=1`, mocked STAC failure graceful fallback, and mocked Sentinel-2/Sentinel-1 STAC contract execution with biophysical bounds (**3/3 PASS**).
2. **`TestDMRVSatelliteLiveSTAC` (opt-in via `LIVE_STAC_INTEGRATION=1`):**
   - Executed live on `2026-12-08` against Planetary Computer / Earth Search STAC (`docs/carbonos-v3/phase-01b/logs/live-stac-integration.log`): **6/6 tests PASSED in 4.97 s** (live Sentinel-2 L2A & Sentinel-1 GRD scenes retrieved for Sundarbans bbox).
