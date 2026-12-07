# ESG Progress Log

Status vocabulary: VERIFIED · PARTIAL · DEMO ONLY · BLOCKED · NOT STARTED.
`CODE_COMPLETE` ≠ `SECURITY_REVIEWED` ≠ `METHODOLOGY_VALIDATED` ≠ `CUSTOMER_PILOT_READY` ≠
`PRODUCTION_APPROVED`; the last two need human/domain sign-off and none are claimed.

---

## Batch 1 — Phase 0 baseline + P0-1 auth & tenancy (branch `esg/p0-security-baseline`)

**Objective.** Establish a measured baseline and close the most dangerous ESG issue: unauthenticated,
client-chosen-tenant access to every `/api/esg` route, plus arbitrary file write via upload names.

**Baseline.** SHA `141e7b5`. See [00-baseline.md](00-baseline.md): build passes; `lint`/`test`
npm scripts missing (CI cannot pass); 6 dMRV tests not runnable without torch/joblib (out of scope).

**Files changed.**
- `inference/esg_rag/auth.py` (new) — JWT verification (JWKS or HS256, fail closed), membership-derived tenant, role permissions.
- `inference/esg_rag/models.py` — `esg_organization`, `esg_membership` (unique org+user, role check constraint); `verified_by_audit` defaults False.
- `inference/esg_rag/router.py` — every route except `/health` behind `require(...)`; tenant from principal; org create/list endpoints; global-corpus writes restricted to operators; bounded upload reads.
- `inference/esg_rag/ingest.py` — filename sanitising, extension allow-list, size cap, hash-named storage under `uploads/<tenant>/`, containment check, corpus allow-list, per-tenant duplicate detection; returns pages so callers never rebuild paths.
- `inference/esg_rag/schemas.py` — `OrganizationCreate`; `QueryRequest` loses `tenant_id`, gains bounds; `IngestResponse.duplicate`.
- `tests/test_esg_security.py` (new, 13 tests); `.gitignore`; `inference/requirements.txt` (+PyJWT).
- `docs/esg/00…06`, this file.

**Data migrations.** New tables only (`create_all`). Existing `default_tenant` rows become
unreachable through the API (no organization has that id) — intended; they were sample data.

**Tests run.**
```
.venv-esg/bin/python -m unittest tests.test_esg_security tests.test_esg_engine
Ran 19 tests … OK
python3 -m unittest tests.test_orchestrator → Ran 34 tests … OK
```

**Security/tenant impact.** Closes T1–T4 and partially T5/T11 (see threat model). The frontend has
no sign-in yet, so live ESG API calls from the SPA now return 401 until P0-4 (IdP) lands.

**Status.** P0-1: CODE_COMPLETE, tests VERIFIED locally. Not SECURITY_REVIEWED by an independent reviewer.

**Blocked.** P0-4 login UI — needs the identity-provider decision.

**Next slice.** P0-2 data authenticity (remove fabricated fallbacks server + client).

---

## Batch 2 — P0-2 data authenticity (branch `esg/p0-security-baseline`)

**Objective.** No ESG workflow returns invented values or self-awarded "verified/audited" labels.

**Files changed.**
- `inference/esg_rag/router.py` — `/extract-footprint` returns 422 on missing/unreadable/empty input; the invented 9-category footprint, `audit_seal`, constant trend and sample-text fallbacks are gone; extraction log never marked verified; `/entity-tree` and `/satellite-insets` demo-org only and labelled `DEMO_SAMPLE`.
- `inference/esg_rag/extractor.py` — regex "standard verified baseline" removed; rule matches carry `confidence: null`; LLM extraction behind `ESG_LLM_EXTRACTION_ENABLED`; utility segment detector reports only matched lines, drops invented meter IDs/invoice metadata/tariff costs, excludes solar export/kVA/kVARh from totals, fixes "Peak" matching inside "Off-Peak" (double count).
- `inference/esg_rag/ingest.py` — parse failures return no pages (no raw-byte or error-text indexing); `.doc` dropped (unsupported).
- `inference/esg_rag/generator.py` — fallback labelled "retrieval-only … not a generated or verified answer"; prompt forbids claiming verification.
- `inference/esg_rag/schemas.py` — `ExtractionResponse` reshaped (`review_status`, `extraction_method`, optional confidence).
- `src/lib/esgApi.js` (new) — bearer-token client; never sends a tenant id; errors surface as messages.
- `src/lib/esgDocumentExtractor.js` — removed electricity 18,640 and Dexterity-baseline fallbacks, invented confidences and assurance labels.
- `src/pages/platform/SaaSDashboard.jsx` — extraction/RAG/factor-sync use `esgFetch`; failures show errors and leave inputs for manual entry; demo sample labelled; "AUDIT VERIFIED" badge, "Audit Traceable Response", default 95 % confidence and 320 ms latency removed; review banner on the metrics step.
- `tests/esg_harness.py` (new shared harness), `tests/test_esg_authenticity.py` (new, 10 tests), `tests/test_esg_engine.py` (old segment test asserting the audit seal replaced by the new suite).
- `scripts/esg-browser-check.mjs` (new) — headless browser check of upload failure, demo labelling, RAG unavailable state, console errors.

**Tests run.**
```
.venv-esg/bin/python -m unittest discover -s tests -p "test_esg*.py"   → Ran 28 tests … OK
python3 -m unittest tests.test_orchestrator                            → Ran 34 tests … OK
npm run build                                                          → exit 0
node scripts/esg-browser-check.mjs (vite dev on :5199)                 → all checks true, 0 console errors, exit 0
```
Playwright MCP could not run (Chrome not installed); the puppeteer check above is the browser evidence.
HawkScan DAST: NOT RUN (no running API and no `HAWK_API_KEY`).

**Still fabricated (open, see register A9–A14, A22–A25).** Dashboard overview KPIs (2,450 tCO2e, "9.3 AI score",
"Audited against ISO 14064-1"), the client category matrix, factor catalogue citations, the `/duckdb-calculate`
engine and the studio components. These need the P1 ledger + calculation engine to replace them, not relabelling.

**Status.** P0-2: CODE_COMPLETE for API and extraction/RAG paths; PARTIAL for the dashboard as a whole.

**Next slice.** P0-3 CI (add `test` script + Python ESG job so the workflow can pass), then P1 domain model
(Alembic, facility, reporting period, activity ledger with Decimal) and factor registry. P0-4 login stays BLOCKED on the IdP decision.

---

## Batch 3 — P1-1 accounting core: ledger, factors, calculation, locks, snapshots

**Objective.** Replace "numbers in React state" with a persisted, tenant-bound, auditable ledger and a
deterministic Scope 1/2 engine, so a period can be calculated, approved, locked and reproduced.

**Files.**
- `inference/esg_rag/accounting.py` (new) — pure Decimal calculation library (units, factor selection, boundary, dual Scope 2, memo items, exceptions).
- `inference/esg_rag/ledger_models.py` (new) — 10 tables on `EsgBase` with composite tenant FKs and dual-control check constraints; `esg_organization`/`esg_membership` moved to `EsgBase`.
- `inference/esg_rag/ledger.py` (new) — domain service: structure, factor governance, activity workflow, calculation runs, lock/restate, snapshot export; audit event per state change.
- `inference/esg_rag/ledger_router.py` (new) — 22 routes; mounted by `router.py`.
- `inference/esg_rag/database.py` — `EsgBase`, Alembic helpers; `init_db` applies migrations.
- `inference/esg_migrations/` (new) — Alembic env limited to ESG tables, migration `0001`.
- `inference/requirements.txt` (+alembic, psycopg2-binary), `inference/requirements-esg.txt` (new, slim ESG deps).
- `tests/test_esg_accounting.py` (12), `tests/test_esg_ledger.py` (16), `tests/esg_harness.py` (SQLite with FK enforcement, or PostgreSQL via `ESG_TEST_DATABASE_URL`; Gemini disabled).
- Docs: `ACCOUNTING_METHODOLOGY.md`, `FACTOR_REGISTRY.md`, `DATA_MODEL.md`, API contracts.

**Data migration.** `0001` creates the ESG tables. On an existing database that already has
`esg_organization`/`esg_membership` from batch 1's `create_all`, stamp or drop those two empty tables before
upgrading (they only ever existed on this branch).

**Tests run.**
```
.venv-esg/bin/python -m unittest discover -s tests -p "test_esg*.py"
  SQLite:      Ran 56 tests … OK (skipped=1: PostgreSQL-only concurrency test)
  PostgreSQL:  ESG_TEST_DATABASE_URL=postgresql+psycopg2://esg@127.0.0.1:55432/esg_test → Ran 56 tests … OK
Alembic: upgrade head + `alembic check` (no drift) + downgrade base + upgrade on PostgreSQL 16 and SQLite → OK
```
PostgreSQL was a disposable local cluster (`initdb` in the session scratchpad, port 55432).

**Covered brief fixtures.** kWh×factor→t; overlapping invoices rejected; unit normalisation/rejection; factor
version change leaves locked report byte-identical; market/location separate; missing market input not
invented; approval + period locks; missing factor is a blocking exception; memo items never net; boundary
rollups (operational/financial/equity); post-approval change via supersede; concurrent approvals single
winner (PostgreSQL); retries idempotent; cross-tenant access 404 and DB-level composite FK rejection.

**Status.** CODE_COMPLETE + tests VERIFIED locally. METHODOLOGY_VALIDATED: no (needs a GHG practitioner).
No UI yet for these routes; no factors shipped (by policy — see FACTOR_REGISTRY.md).

**Next.** CI workflow; members/invitations; ledger UI screens; replace fabricated dashboard KPIs (A24) with ledger data.

---

## Batch 4 — P0-3 CI that can pass

- `.github/workflows/esg-ci.yml` (new): backend job (orchestrator tests, ESG suites on SQLite and a PostgreSQL 16 service, `alembic check`); frontend job (lint, unit, build, Playwright).
- `package.json`: `lint` (= `tsc`) and `test` (`node --test`) scripts now exist; `@playwright/test` dev dependency.
- `playwright.config.ts`: `webServer` (vite on :3000) so the suite is self-contained; the "mobile-chromium" project now really uses Chromium.
- `tests/e2e/esg-authenticity.spec.ts` replaces the ad-hoc `scripts/esg-browser-check.mjs`; `tests/js/esgDocumentExtractor.test.mjs` (new).
- `frontend-quality.yml`: `npm test -- --runInBand` (Jest flag) → `npm test`. Its contract job still fails on pre-existing findings (not ESG).
- Evidence: [TEST_EVIDENCE.md](TEST_EVIDENCE.md). CI itself has **not run** (nothing pushed).

---

## Batch 5 — P1-2 members and invitations

- `inference/esg_rag/members.py` (new): member list/role change/removal (owner-only owner changes, last-owner protection), invitations (hashed single-use tokens, 7-day expiry, verified-email binding, revocation), all audited.
- `auth.py`: `Identity.verified_email` from OIDC `email` + `email_verified`.
- `tests/test_esg_members.py` (6 tests). ESG suites: Ran 62 — OK on SQLite (1 skipped) and PostgreSQL.
- Limitation: CarbonOS does not send email; the inviter shares the one-time token. Needs an email provider decision.

---

## Batch 6 — P1-3 workspace UI, OIDC sign-in, standalone ESG service

**Objective.** Make the brief's customer journey usable in a browser without editing code or the database.

- `inference/esg_app.py` (new): ESG API without torch/farmers stack; request ids, no stack traces, security headers, `/healthz` `/readyz`, production config validation. `tests/test_esg_app.py` (2).
- New API: `/me`, `/activity-types`, `/periods/{id}/calculations`; `document_id` in extraction responses.
- `src/lib/esgAuth.js` (new): OIDC Authorization Code + PKCE via `oidc-client-ts` (any OIDC provider: set `VITE_OIDC_ISSUER`, `VITE_OIDC_CLIENT_ID`, optional `VITE_OIDC_AUDIENCE`); tokens in sessionStorage, never localStorage. Test-only token hook compiled in only when `VITE_E2E_TEST_HOOK=true` (verified absent from the production bundle).
- `src/pages/platform/esg/` (new): `/platform/esg` workspace — sign-in, invitation acceptance, organization create/switch, demo badge; Setup (legal entities, facilities, periods), Emission factors (cited drafts, second-person approval), Activity ledger (manual or document-extracted values with evidence, submit/approve/reject/correct), Calculation & reports (totals, exceptions, line trace, preparer-≠-approver lock, restatement, CSV/JSON export), Members & invitations, Audit trail. Explicit loading/empty/error states; labelled controls; keyboard focus rings; works at 320 px.
- `tests/e2e/esg-journey.spec.ts` (new): three users through the real UI and API — create org → structure → invite two colleagues (verified-email links) → cited factor approved by another admin → contributor enters 10 MWh with evidence and submits → owner approves → contributor calculates (5 tCO₂e; market-based "Not reported") → owner locks → two CSV exports byte-identical → audit trail entries. Plus signed-out visitor sees no data.

**Tests run.**
```
ESG unittest  SQLite: Ran 65 — OK (1 skipped) · PostgreSQL 16: Ran 65 — OK
npm run lint / npm test / npm run build → OK
ESG_PYTHON=../.venv-esg/bin/python npx playwright test → 24 passed (desktop, tablet, 375 px, 320 px)
```

**Status.** CODE_COMPLETE; journey VERIFIED locally with an HS256 test token. **Not verified against a real
identity provider** — needs a provider instance (choice still open) and its JWKS/issuer/audience/client id.

**Not done.** Bangla localisation of the new workspace (English only); PDF export; email delivery of invitations;
the legacy `/platform/saas-dashboard` still shows fabricated overview KPIs (register A24).

---

## Batch 7 — Legacy dashboard labelled DEMO; P1-4 E/S/G metrics and disclosure coverage

- Legacy `/platform/saas-dashboard`: fixed DEMO banner linking to `/platform/esg`; assurance/compliance claims removed (register A24).
- `metrics_catalog.py` (17 aggregated E/S/G metrics, fixed units, validated breakdowns, no individual records), `disclosures_catalog.py` (GRI selected + IFRS S2 templates, references flagged for verification).
- Tables `esg_metric_observation`, `esg_disclosure_response` — migration `0002` (adds tables only; verified on PostgreSQL + SQLite, no drift, downgrade/upgrade).
- `esg_metrics.py`: observation workflow (duplicate rejection, SoD, supersede), coverage computation from locked snapshots + approved metrics, response workflow (NOT_APPLICABLE needs rationale; approval blocked while data missing or narrative absent; publish admin-only, then read-only), CSV gap report.
- Period lock now also requires no pending metric observations; approved metrics are part of the input hash and the snapshot (`esg_metrics`).
- UI: "E/S/G metrics" and "Disclosures" tabs. Journey e2e extended (water metric → approval → disclosure coverage shows Scope 2 evidence, Scope 3 gap, no "compliant").
- Tests: ESG unittest Ran 72 — OK on SQLite (1 skipped) and PostgreSQL; Playwright 28 passed (4 viewports).

---

## Batch 8 — Hardening: prompt injection, rate limits, CSV injection

- `ratelimit.py` (new): per-user sliding window on `/query` (AI) and `/ingest`, `/extract-footprint` (uploads); 429 + `Retry-After`. In-process only (documented ceiling).
- `SafeCsvWriter` for snapshot and gap-report CSV exports (formula injection).
- `tests/test_esg_hardening.py` (5): injected document cannot pull another tenant's content into the LLM prompt and sits after the untrusted-data rules; rate limits per user; CSV neutralisation incl. a malicious organization name in an exported report.
- ESG unittest: Ran 77 — OK on SQLite (1 skipped) and PostgreSQL.

---

## Batch 9 — Documentation consolidation and full verification

- Phase 0 docs renamed to the maintained deliverable names (ARCHITECTURE, THREAT_MODEL, ROADMAP, API_CONTRACTS); new
  `README.md` index, `DOCUMENT_AI_EVALUATION.md` (status: not evaluated), `RELEASE_READINESS.md` (gates + human actions).
- `playwright.config.ts`: quote the Python path (repo paths with spaces/parentheses broke the API web server).
- Full gate: ESG unittest 77 OK on SQLite (1 skipped) and PostgreSQL 16; orchestrator 34 OK; lint/unit/build OK;
  Playwright 28 passed on 4 viewports.

---

## Batch 10 — Zero-Friction Isolated Demo Mode & Dual Control Persona Simulation

**Objective.** Provide direct entry to `/platform/esg` in a safe, isolated demo configuration without visible login/signup screens or external IdP subscriptions, while maintaining fail-closed tenant isolation, dual-control segregation of duties, and zero client-specified tenant trust.

**Files changed.**
- `inference/esg_rag/demo.py` (new) — Zero-friction demo router with `POST /api/esg/demo/session` (ephemeral tenant creation `demo-<hex>`, seeds realistic Bangladesh benchmarks for East Delta University, Revoo EV, PolyJute Asia), `POST /api/esg/demo/reset` (cascading cleanup across 11 child tables and re-seeding while preserving org ID), `GET /api/esg/demo/status`.
- `inference/esg_rag/auth.py` — Strict fail-closed `get_access_mode()` defaulting to `"protected"`; returns `""` when `ESG_AUTH_JWT_SECRET` is unconfigured/empty to guarantee 503 instead of falling back to ephemeral keys.
- `inference/esg_rag/router.py` — Mounted demo sub-router under `/api/esg/demo`.
- `src/lib/esgAuth.js` — Auto-provisions demo session via `/api/esg/demo/session` when unauthenticated; stores session tokens strictly in `sessionStorage` (cleared on tab close); exposes `switchDemoPersona()` and `resetDemoSession()`.
- `src/pages/platform/esg/EsgWorkspace.jsx` — Direct access without auth wall; renders persistent `DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED` watermark banner with tenant ID, Dual Control persona toggle (`Owner (Submitter)` vs `Auditor (Reviewer)`), and "Reset Demo" button.
- `tests/test_esg_demo_mode.py` (new, 5 tests) — Tests demo bootstrap, incognito cross-tenant isolation, dual-control reviewer persona approval, tenant reset idempotency, and fail-closed denial in protected mode.
- `tests/test_esg_security.py` — Updated route enumeration and fail-closed checks.
- Docs: `FULL_COMPLETION_MATRIX.md`, `DEMO_MODE_SECURITY.md`, `FACTOR_SOURCE_REGISTER.md`, `REPORTING_FRAMEWORK_MAPPING.md`, `DEPLOYMENT_AND_RECOVERY.md`, `EXTERNAL_APPROVALS_REQUIRED.md`, `NO-LOGIN-DEMO-IMPLEMENTATION.md`, updated `RELEASE_READINESS.md`.

**Tests run.**
```
python -m unittest discover -s tests -p "test_esg*.py" → Ran 85 tests … OK (1 skipped: PostgreSQL-only)
python -m unittest tests.test_orchestrator             → Ran 34 tests … OK
python -m orchestrator doctor                          → 0 issues found
npm test                                               → 2 passed
npm run build                                          → exit 0
```

**Status.** `ESG_FEATURE_COMPLETE: VERIFIED`, `DEMO_READY: VERIFIED`. `PILOT_READY: GATED`, `PRODUCTION_READY: GATED` (gated on external IdP, accredited verifier review, DPA/penetration testing).

---

## Batch 11 — Demo Mode Safeguards, Explicit Error/Expiry UX, CI Parity & Regression Expansion

**Objective.** Harden no-login isolated demo controls (keeping Gemini active behind a UTC daily cap, enforcing per-demo-org upload quotas, stamping exported demo reports, surfacing `401`/`403`/`429`/`503` and expired-token recovery without silent mock substitution, requiring inline reset confirmation), align Playwright & CI parity, and sync documentation while keeping legacy `/platform/saas` UI edits and scheduled TTL reaper explicitly deferred pre-public-launch.

**Files changed.**
- Backend safeguards & demo export labels: `inference/esg_rag/demo.py`, `inference/esg_rag/router.py`, `inference/esg_rag/bill_router.py`, `inference/esg_rag/generator.py`, `inference/esg_rag/ledger.py`.
- Frontend error/expiry/reset UX & upload warnings: `src/lib/esgApi.js`, `src/lib/esgAuth.js`, `src/pages/platform/esg/EsgWorkspace.jsx`, `src/pages/platform/esg/DemoSessionControls.jsx` (new), `src/pages/platform/esg/BillAnalysisPanel.jsx`, `src/pages/platform/esg/BillIntakeWizard.jsx`, `src/pages/platform/esg/bill-wizard/Step1Upload.jsx`, `src/pages/platform/esg/EvidenceAssistantPanel.jsx`.
- Playwright & regression tests: `playwright.config.ts`, `tests/e2e/esg-demo-session.spec.ts` (new), `tests/e2e/bill-intake-wizard.spec.ts`, `tests/test_esg_demo_mode.py`.
- Docs: `docs/esg/NO-LOGIN-DEMO-IMPLEMENTATION.md`, `docs/esg/PROGRESS.md`.

**Tests run.**
```
python -m unittest tests.test_esg_demo_mode -v         → Ran 10 tests in 47.670s … OK
python -m unittest discover -s tests                  → Ran 443 tests in 195.000s … OK (skipped=6)
npm test                                              → 88 passed, 0 failed
npm run check:colors                                  → PASSED (0 raw hex class literals)
npm run check:contrast                                → PASSED (74 token pairs >= 4.5:1)
npm run build                                         → exit 0 (29.05s)
python -m orchestrator.cli doctor / lint / frontend-check --area all → exit 0 (ok: true)
npx playwright test esg-demo-session bill-intake-wizard esg-journey esg-authenticity --project=desktop-chromium → 12 passed (1.0m)
```

**Deferred Pre-Public-Launch.** Scheduled SQL/disk/Chroma TTL cleanup + active demo workspace cap + `local_dev` loopback verification (and Regression Test #12), plus legacy `/platform/saas` attestation/`AI score` copy cleanup.

