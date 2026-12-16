# 01 — Baseline and Integration Verification (Gate A)

## 1. Repository State, Ancestry & Branch Baseline

- **Repository:** `https://github.com/akramrafid/CarbonOS`
- **Production reference (read-only; never deployed or mutated in 04A):** `https://carbon-os-beta.vercel.app/`
- **Preceding branch (`upgrade/carbonos-v3-phase-03`):**
  - Final documentation HEAD: `1b7de8065cea50fbe4419e432ad83cd8e63c47a1`
  - Final code SHA: `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d`
  - Verified diff `c366d2a..1b7de80`: **6 files changed, exclusively under `docs/carbonos-v3/`** (`phase-03/17_PERFORMANCE_AND_QA_EVIDENCE.md`, `18_FULL_REGRESSION_AND_CI_REPORT.md`, `19_PHASE_03_ACCEPTANCE_REPORT.md`, `phase-03r/00_RECOVERY_SUMMARY.md`, `03_PERFORMANCE_CLOSURE.md`, `04_REGRESSION_AND_ACCEPTANCE.md`). Zero runtime, test, or workflow files changed in `1b7de80`.
- **Current `origin/main` at Phase 04A start:** `81085e8549b168357c52839517806d9756cca0f0`
  - Verified ancestry: clean merge commit bringing `upgrade/carbonos-v3-phase-03` (`1b7de8065cea50fbe4419e432ad83cd8e63c47a1`) into `main` (previously `e7fd71862c5ffacae65ec51bee86563b2cc60642`) at explicit owner instruction prior to Phase 04A.
  - Verified tree diff `git diff 1b7de80..81085e8`: **0 bytes (tree-identical)**.
- **Phase 04A branch & isolated worktree:**
  - Branch: `upgrade/carbonos-v3-phase-04a` (created cleanly from `81085e8549b168357c52839517806d9756cca0f0`)
  - Isolated worktree: `E:\cos-phase-04a` (`npm ci` installed 523 locked packages, 0 vulnerabilities; original workspace `e:\Carbon Credit BD` untouched).

---

## 2. Independent Verification of Reported Phase 03-R GitHub Actions Runs

Every workflow run reported at handoff was independently inspected via `gh run view <id> --json headSha,status,conclusion,jobs`:

| Workflow | Commit SHA | Run ID | Verified Job IDs | Conclusion | Scope Notes |
| --- | --- | --- | --- | --- | --- |
| `frontend-quality` | `1b7de8065cea50fbe4419e432ad83cd8e63c47a1` | `49775321966` | `153344336169` | `success` | Final docs-only HEAD |
| `esg-ci` | `1b7de8065cea50fbe4419e432ad83cd8e63c47a1` | `49775322118` | `153344336200` (backend), `153344336646` (mutation), `153344336657` (django), `153344336865` (frontend) | `success` | Final docs-only HEAD |
| `frontend-quality` | `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d` | `49770014931` | `153326119270` | `success` | Final code SHA |
| `esg-ci` | `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d` | `49770014848` | `153326118325` (backend), `153326118819` (mutation), `153326118823` (django), `153326118836` (frontend) | `success` | Final code SHA |
| `phase03-qa` | `c366d2addf5a1d4a2c108d43ce8b9855c76ead9d` | `49770014873` | `153326119389` (qa) | `success` | Final code SHA (skipped on `1b7de80` via `paths-ignore: ["docs/**"]`, verified safe) |

### Confirmed Non-Overlapping Baseline Test & Quality Counts (at `c366d2a` / `1b7de80`)
- **JS unit suite (`npm test`):** `217` passed, `0` failed.
- **Primary Playwright E2E (`esg-ci` Chromium 4 viewports):** `431` passed, `13` skipped, `0` failed.
- **Cross-browser Playwright E2E (`phase03-qa` Firefox/WebKit):** `39` passed, `3` skipped, `0` failed.
- **Automated axe-core audits (`phase03-qa` EN + BN, dark + light):** `36` route/theme/language audits, `0` critical/serious violations.
- **Django suite (`farmers_ai` + `national_registry_bridge`):** `28` passed, `0` failed.
- **Mandatory 7 scientific/security Python modules in CI:** `37` passed (`test_tenant_isolation`, `test_carbon_security`, `test_scientific_integrity`, `test_provenance_contract`, `test_phase01b_security_rbac`, `test_p1_p2_institutional`, `test_db_ownership_enforcement`).
- **Mutation score on `inference/esg_rag/accounting.py`:** `81.93%` (threshold `>= 80%` preserved).

---

## 3. Security & Workflow Audit Findings (Gate A)

Rather than trusting green CI badges alone, Phase 04A audited the preview isolation, CORS-simple demo bootstrap, workflow triggers, and tenant boundaries directly in code:

1. **Evidence Vault Preview Isolation (`inference/esg_rag/document_preview.py`, `bill_router.py`, `DocumentReview.jsx`) — VERIFIED SAFE:**
   - Original uploaded bytes are NEVER rendered in an `<iframe>`, `<object>`, or `<embed>` on the app origin.
   - `GET /api/esg/bills/{id}/document/pages/{page}` re-renders PDF/image pages server-side under `PDFIUM_LOCK` into a fresh PNG with `Content-Security-Policy: default-src 'none'; sandbox`, `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`.
   - `DocumentReview.jsx` fails closed (`data-preview-unavailable`) if `blob.type !== 'image/png'` or dimensions are invalid.
   - `GET /api/esg/bills/{id}/document` enforces `Content-Disposition: attachment` with magic-byte-derived extension (`_download_type`).
2. **CORS-Simple `POST /api/esg/demo/session` (`inference/esg_rag/demo.py:410`) — FINDING IDENTIFIED & FIXED IN 04A:**
   - **Cookie/CSRF/Tenant risk to real tenants:** **NONE** (`CORSMiddleware` sets `allow_credentials=False`; pure Bearer JWT; `esg_app.py:validate_config()` refuses `ESG_ACCESS_MODE != 'protected'` when `ESG_ENV=production`).
   - **Residual finding:** Because `c366d2a` removed the `Content-Type: application/json` header to eliminate the CORS preflight on demo bootstrap, an untrusted cross-site page could submit a blind CORS-simple `POST /api/esg/demo/session` and trigger demo-DB tenant seeding up to the per-IP rate limit.
   - **Phase 04A surgical fix (`inference/esg_rag/demo.py`):** Added strict `_allowed_demo_origins()` verification against `ALLOWED_ORIGINS` whenever a browser `Origin` header is present on `POST /api/esg/demo/session`, returning `403` for untrusted origins while preserving zero-preflight speed for allowed origins and allowing non-browser (absent-`Origin`) API tests. Verified by `tests/test_esg_phase04a_security.py`.
3. **QA Workflow Branch Filter (`.github/workflows/phase03-qa.yml`) — FINDING IDENTIFIED & FIXED IN 04A:**
   - `phase03-qa.yml` previously triggered only on `branches: [upgrade/carbonos-v3-phase-03]`. Updated to `[upgrade/carbonos-v3-phase-03, upgrade/carbonos-v3-phase-04a]` so axe-core, cross-browser E2E, screenshots, and 3-run Lighthouse run automatically on Phase 04A exact code SHAs.

---

## 4. Explicit Owner Approvals Recorded for Phase 04A

- **Interim ESG Mobile Performance Guard (Gate H):** Owner explicitly approved temporary ESG mobile guard (`Perf >= 85`, `LCP <= 4.2 s`, `CLS <= 0.1`, `TBT <= 150 ms` on `/platform/esg*`) during Phase 04A while keeping the original `>= 90 / <= 2.5 s` target unchanged and strict `>= 90 / <= 2.5 s` on `/`, `/carbon-monitoring`, `/platform/marketplace` (desktop `>= 95`).
- **Offline/Local CPU Data & Model Policy (Gates C–E):** Strictly offline/local CPU execution with zero paid external API calls and zero uploads of repository or evidence data; real-world accuracy stays explicitly `NOT_EVALUABLE`.
