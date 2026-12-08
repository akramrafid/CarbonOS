# 13 — Repository Hygiene & Safe Cleanup Inventory

- **Policy Applied:** Every candidate deletion was verified via `grep` across `src/`, `tests/`, `scripts/`, `.github/`, and `package.json`. **Only demonstrably 0-reference obsolete files were deleted in Phase 01A.** All uncertain or test-referenced items are preserved and documented below.

---

## 1. Safely Deleted Files (Confirmed Zero References)

| Deleted Path | Proof of Zero References | Reason for Removal |
|---|---|---|
| `src/assets/vite.svg` | `0` refs in `src/`, `tests/`, `scripts/`, `.github/`, `package.json` | Obsolete Vite scaffold logo |
| `src/assets/typescript.svg` | `0` refs in `src/`, `tests/`, `scripts/`, `.github/`, `package.json` | Obsolete Vite scaffold logo |
| `test_home.cjs` | `0` refs anywhere in repo | Ad-hoc root scratch script |
| `test_nav.cjs` | `0` refs anywhere in repo | Ad-hoc root scratch script |
| `scripts/run_e2e_screenshots.mjs` | `0` refs anywhere in repo; imported uninstalled `puppeteer` | Broken legacy Puppeteer script superseded by Playwright |
| `backend/db.sqlite3-shm`, `backend/db.sqlite3-wal` *(excluded during `7ece727` reconciliation)* | Ephemeral SQLite WAL lock binaries (2.04 MB) | Runtime DB binaries must never enter Git history |

---

## 2. Preserved Legacy / Uncertain Items (Documented for Phase 01B / Phase 2 — NOT Deleted)

| Item / Directory | Current References Found | Why Preserved in Phase 01A | Recommended Disposition |
|---|---|---|---|
| **11 Commented-Out Legacy Landing Components** (`Hero.jsx`, `TrustBar.jsx`, `ClientShowcase.jsx`, `LiveMetrics.jsx`, `PlatformModules.jsx`, `CorporateSaaSPipeline.jsx`, `Roadmap.jsx`, `SectorFocus.jsx`, `Philosophy.jsx`, `FrameworkAlignment.jsx`, `Pricing.jsx`) | Referenced by `tests/js/phase7_motion_innovation.test.mjs`, `phase8_slop_eraser.test.mjs`, `responsiveness.test.mjs`, and `Home.jsx` comments (`4`–`17` refs each) | Deleting before updating static JS tests would break existing test suite | Remove cleanly alongside test updates during **Phase 2** homepage replacement. |
| **`akstack` Framework Files** (`orchestrator/`, `agents/`, `phases/`, `templates/`, `pyproject.toml`) | `tests/test_orchestrator.py` (35 tests) and `.github/workflows/frontend-quality.yml` (`python -m orchestrator.cli frontend-check --area all`) | Actively invoked by CI contract gate | Decouple `pyproject.toml` packaging in **Phase 01B/01C** once owner approves relocating `akstack` tooling. |
| **Root Prompt Markdown Files** (`CarbonOS_Claude_*.md`, `CarbonOS_ESG_*.md`, `CODEBASE_AUDIT.md`, `PROJECT_REVIEW.md`) | Historical project provenance documents | Preserves historical research/prompt provenance | Archive under `docs/archive/` in **Phase 01B** with owner sign-off. |
| **`backend/ml_pipeline/dummy_datasets/`** | Referenced by local ML pipeline smoke scripts | Preserves ML pipeline reproducibility until real dataset pipeline lands | Replace with synthetic generator fixture or move outside repo in **Phase 5**. |
| **`qa/`, `qa-screenshots/`, `scratch/`** | Historical visual regression evidence from prior phases | Preserves historical provenance | Archive or clean out tracked screenshot bloat once Phase 2 visual baseline replaces it. |
