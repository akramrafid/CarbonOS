# 19 — Full Local and Remote CI Results

Classification: PASS · FAIL · BLOCKED · NOT EVALUABLE. Local machine: Windows 11, Python 3.13, Node 24; suites run
one at a time (running the Python suite and Playwright together exhausts memory on this machine).

## Remote CI

### Exact code commit `3bc56fb` (all three workflows)

| Workflow | Run | Conclusion | Detail |
| :--- | :--- | :--- | :--- |
| frontend-quality | [48513277927](https://github.com/akramrafid/CarbonOS/actions/runs/48513277927) | success | lint, typecheck, design contract (`frontend-check --area all`), colours, contrast, env check, `npm test`, dependency audit, build |
| esg-ci | [48513277936](https://github.com/akramrafid/CarbonOS/actions/runs/48513277936) | success | orchestrator 35 ✓ · ESG SQLite 370 ✓ (4 skipped) · OCR smoke 1 ✓ · grid ✓ · dMRV 71 ✓ (3 skipped) · ESG PostgreSQL 370 ✓ (2 skipped) · Alembic model parity ✓ · **mutation 81.93 % (≥ 80 %)** · Django 28 ✓ · frontend checks + **E2E 438: 403 passed, 35 skipped, 0 failed, 0 flaky** |
| phase03-qa | [48513277913](https://github.com/akramrafid/CarbonOS/actions/runs/48513277913) | success | axe 0 violations (26 English + 10 Bangla audits) · 182 + 20 + 182 screenshots · Lighthouse 3 runs × 6 routes × 2 profiles · Firefox/WebKit subset 33 passed, 3 skipped, 0 failed, 0 flaky |

Previous runs for comparison: `6adcbf0` frontend-quality **failure** (source-heuristics, fixed in `6f437c8`),
phase03-qa **failure** (two serious axe rules, two cross-browser test defects; fixed in `4b85c7e`, `3bc56fb`).

### `39a22a8` (Atlas captions/badges, demo-notice i18n, docs)

| Workflow | Run | Conclusion | Detail |
| :--- | :--- | :--- | :--- |
| frontend-quality | [49092259395](https://github.com/akramrafid/CarbonOS/actions/runs/49092259395) | success | as above |
| esg-ci | [49092259489](https://github.com/akramrafid/CarbonOS/actions/runs/49092259489) | success | orchestrator 35 ✓ · ESG SQLite 370 ✓ (4 skipped) · dMRV 71 ✓ (3 skipped) · ESG PostgreSQL 370 ✓ (2 skipped) · mutation 81.93 % · Django 28 ✓ · **E2E 438: 403 passed, 35 skipped, 0 failed, 0 flaky** |
| phase03-qa | [49092259405](https://github.com/akramrafid/CarbonOS/actions/runs/49092259405) | success | axe 0 violations (26 + 10 audits) · 182 / 20 / 182 screenshots, 0 not-ready, 0 overflow, 0 non-200 in *after* · Lighthouse: homepage mobile 95 (93–95), LCP 2,412 ms; workspace mobile 77 · Firefox/WebKit 33 passed, 3 skipped, 0 failed, 0 flaky |

### After `39a22a8`

`fcfd55c` hardens the Evidence Vault preview (security review finding, doc 18) and is pushed together with these
results documents; its CI runs on the branch head and is reported in the final delivery report rather than here (a
commit cannot record its own CI).

## Browser skip inventory (esg-ci, 35)

| Skips | Spec | Reason | Required behaviour lost? |
| :--- | :--- | :--- | :--- |
| 10 | `phase02-marketing.spec.ts` (5 tests × tablet, mobile) | `desktopOnly()`: each loops over 7 viewports and both themes itself | No (Phase 02 inventory, doc 01 §3.2) |
| 22 | `phase03-atlas.spec.ts` (11 tests × tablet, mobile) | Contract behaviour (parsing, cancellation, labels) is viewport-independent; phone layout is covered by screenshots | No |
| 3 | `phase03-workspace.spec.ts` | Sidebar test skipped on phones; drawer test skipped on desktop/tablet (each runs where its layout exists) | No |

Cross-browser subset (3): the drawer test on desktop Firefox and desktop WebKit, the sidebar test on mobile WebKit —
same reason. **WebKit is not Safari**; no actual Safari or screen-reader testing was performed.

**Phase 03-R:** the 22 Atlas skips did hide runnable coverage. The contract passes at tablet and phone widths (22/22),
so the skip was removed (`fff7c01`): **35 → 13 skips**. The seven security and scientific modules listed in doc 18 now
run in esg-ci (37 tests). The baseline screenshot step no longer waits out a readiness marker the Phase 02 build never
renders (53 min → minutes). Details and final-commit CI: `docs/carbonos-v3/phase-03-recovery/`.

## Local

| Suite | Result | Notes |
| :--- | :--- | :--- |
| `npm test` (node:test) | 213 / 213 PASS | includes `atlasAnalysisContract.test.mjs` (11) |
| lint / typecheck | 0 errors / PASS | 277 lint warnings, none errors |
| `frontend-check --area all` | PASS | |
| `check:colors`, `check:contrast`, `env:check` | PASS | |
| production build | PASS | |
| Python, all of `tests/` | 526 run: **518 passed, 7 skipped, 1 load error** | the load error is `test_db_ownership_enforcement` (needs Django and Alembic in one interpreter); in an isolated venv with both it passes **4/4** |
| Skips (7) | 3 opt-in live STAC; PostgreSQL concurrency and pg_constraint parity (run in CI on PostgreSQL); OCR smoke (no Tesseract locally; passes in CI); real-bill samples (none in repo) | none hides required behaviour |
| `test_dmrv_atlas_contract.py` (real API) | 5 / 5 PASS | doc 11 |
| Django `farmers_ai`, `national_registry_bridge` | 28 / 28 PASS | backend venv |
| Atlas E2E (desktop-chromium) | 11 / 11 PASS | intercepted API |
| Other local E2E | NOT EVALUABLE locally | dev server and SQLite API on this machine answered in up to 4 s and the demo-session limiter tripped on repeated runs; CI is authoritative |

## Phase 02 baseline failures (6) — reproduced and closed

All six were test-environment causes (doc 01 §3.1): a Windows SQLite cleanup order and live-EO credential leakage from
`inference/.env` into offline tests. In the local full run none of them fails. No assertion was weakened.

## Pixel inspection

Credential-absent behaviour: honest unavailable state (`4da10c3`); credential-present contract: 6 mocked tests in
`tests/js/copernicusServer.test.mjs` (PASS). Real Copernicus integration: **BLOCKED** (no authorized credentials).

## Not evaluable / blocked

Real external EO (Copernicus, Earth Engine) · real-corpus Copilot retrieval (no licensed corpus) · production backend
status (not inspected; no deployment or production change was made) · actual Safari · screen readers.
