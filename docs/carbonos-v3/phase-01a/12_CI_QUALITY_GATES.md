# 12 — CI Quality Gates Report

- **Updated Workflows:** `.github/workflows/frontend-quality.yml` and `.github/workflows/esg-ci.yml`
- **Security Posture:** Both workflows enforce minimal top-level `permissions: { contents: read }`, concurrency cancellation on superseded runs, zero secret exposure to untrusted PRs, and fail-fast exit semantics (no `|| true` masking on required gates).

---

## 1. Workflow Responsibility Split (Eliminating Redundancy)

| Workflow | Trigger | Required Quality Gates Enforced |
|---|---|---|
| **`.github/workflows/frontend-quality.yml`** *(Fast Frontend PR Gate)* | `pull_request`, `push` (`main`, `master`, `upgrade/**`) | 1. `python -m orchestrator.cli frontend-check --area all`<br>2. Node 22 + locked `npm ci`<br>3. `npm run env:check` (env template & `NEXT_PUBLIC_*` secret guard)<br>4. `npm run audit:deps` (`npm audit --audit-level=high`)<br>5. `npm run lint` (real ESLint across all 398 `src/` files)<br>6. `npm run typecheck` (real `checkJs: true` across 21 core modules)<br>7. `npm run check:colors` & `npm run check:contrast`<br>8. `npm test` (118 JS unit/regression tests)<br>9. `npm run build` (Next.js 16 production build)<br>10. Local production `next start` + `playwright test tests/e2e/phase01a-smoke.spec.ts` (5 viewports, 8 routes, signed-out state, axe-core capture) |
| **`.github/workflows/esg-ci.yml`** *(Full Backend, Scientific, Migration & E2E Gate)* | `pull_request`, `push` (`main`, `master`, `upgrade/**`) | 1. `backend`: Postgres 16 service + ESG SQLite & Postgres suites + OCR smoke + BD grid + dMRV suites + **BOTH** `esg_migrations` (`command.check`) & `carbon_migrations` (`command.upgrade head`) verification<br>2. `mutation`: `mutmut` mutation testing on `accounting.py` (`>= 80%` threshold)<br>3. `django-backend`: `backend/manage.py test farmers_ai national_registry_bridge`<br>4. `frontend`: Node 22 + `npm ci` + `env:check` + `audit:deps` + `lint` + `typecheck` + `test` + `build` + full-stack Playwright E2E against live `esg_app:app` |

---

## 2. CI Fixes Applied in Phase 01A

- Added missing `permissions: { contents: read }` and `concurrency` group to `frontend-quality.yml`.
- Upgraded CI Node runtime from `20` to `22` LTS across both workflows.
- Added `npm run env:check`, `npm run audit:deps`, and `npm run typecheck` to both workflows.
- Added `carbon_migrations` (`0001`–`0006`) Alembic upgrade check alongside existing `esg_migrations` (`0001`–`0013`) schema drift check.
- Replaced redundant unbuilt dev-mode duplicate Playwright run in `frontend-quality.yml` with the fast, deterministic production-build `phase01a-smoke.spec.ts` gate.
- Note: Actual GitHub Actions runner execution will trigger upon pushing `origin/upgrade/carbonos-v3-phase-01a` (remote CI execution status is verified on GitHub after push).
