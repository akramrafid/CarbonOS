# 03 — Conflict Resolution & Regression Verification Log

- **Integration Branch:** `upgrade/carbonos-v3-phase-01a`
- **Reconciliation Checkpoint Commit:** `ac1bd7050dd25c14c85468b6959b2f8d4b61ac5e`

---

## 1. Itemized Conflict & Compatibility Resolutions

| # | File(s) Affected | Source Commit | Conflict / Defect Type | Resolution Applied | Regression Coverage Verified |
|---|---|---|---|---|---|
| 1 | `src/views/platform/esg/ComplianceAndBoundariesPanel.jsx`, `RegulatoryExportsSection.jsx`, `Scope3Panel.jsx` | `7ece727` | Git directory-rename conflict (`src/pages/` renamed to `src/views/` in `bab4ed7`) + missing Next.js `'use client';` directive | Accepted relocated `src/views/platform/esg/*` paths and added `'use client';` at top of all 3 React client panels | `next build` (PASS, 44 routes) + `tests/js/esgPhase3Wiring.test.mjs` (PASS) |
| 2 | `backend/db.sqlite3-shm`, `backend/db.sqlite3-wal` | `7ece727` | Accidental commit of 2.04 MB binary SQLite WAL/SHM runtime lock files | Removed via `git rm -f` prior to checkpoint commit; confirmed `.gitignore` ignores `*.sqlite3-*` | `git status` & `git diff --cached` verified zero binary SQLite artifacts |
| 3 | `src/views/company/Careers.jsx` | `5920144` | Re-introduced Vite `import { Link } from 'react-router-dom'` & `<Link to=...>` (package uninstalled in Next.js 16) | Replaced with `import Link from 'next/link'` and `href=` attributes | `next build` (PASS) + ESLint (0 errors) |
| 4 | `src/features/carbon-monitoring/components/vvb/VvbAuditPortalCard.jsx` | `7ece727` | Used Vite `import.meta.env.VITE_CARBON_API_URL` (throws `TypeError` in Next.js) & missing `'use client';` | Added `'use client';` and switched to `process.env.NEXT_PUBLIC_FASTAPI_API_URL || ''` | `next build` (PASS) + ESLint (0 errors) |
| 5 | `src/views/platform/MRVDashboard.jsx` | `7ece727` | Referenced `<DataProvenanceBadge />` at line 346 without importing it (caught by new ESLint `react/jsx-no-undef`!) | Added `import { DataProvenanceBadge } from '@/components/ui/DataProvenanceBadge';` | ESLint (`0` errors) + Playwright smoke `/platform/mrv-dashboard` (HTTP 200, 0 pageErrors) |
| 6 | `tests/js/dmrvProvenanceBadges.test.mjs`, `tests/js/esgPhase3Wiring.test.mjs` | `7ece727` | Hardcoded legacy `src/pages/platform/...` paths caused `ENOENT` in `npm test` | Updated paths to `src/views/platform/...` | `npm test` (118/118 PASS) |
| 7 | `src/lib/esgAuth.js`, `src/lib/esgApi.js`, `tests/js/esgAuth.test.mjs` | `375ecf2` | Extensionless relative imports (`./esgApi`, `./safeStorage`, `./esgDemoFixtures`) broke native Node ESM; test lacked `window.sessionStorage` mock for `safeStorage.js` | Added explicit `.js` extensions on relative imports and aligned `esgAuth.test.mjs` with `safeStorage` + `NEXT_PUBLIC_FASTAPI_API_URL` contract | `node --test tests/js/esgAuth.test.mjs` (5/5 PASS) + `next build` (PASS) |
| 8 | `inference/esg_rag/ledger_router.py` (`source_document_id`) & `tests/test_esg_evidence_links.py` | `d4545ac` | `origin/main` had `_check_source_document` (404 on unknown IDs) but missed `Field(None, min_length=1, max_length=36)` (422 on empty/oversized IDs) | Restored `Field(None, min_length=1, max_length=36)` on all 4 Pydantic input models (`ActivityIn`, `ActivityPatch`, `Scope3In`, `MetricIn`) and added `tests/test_esg_evidence_links.py` | `pytest tests/test_esg_evidence_links.py` (PASS within 327/327 ESG suite) |
| 9 | `inference/carbon_monitoring/report_generator.py` | `7efe55f` | Trailing whitespace flagged by `git diff --check` | Normalized trailing spaces and EOF newline cleanly | `git diff --cached --check` (Exit 0) |
