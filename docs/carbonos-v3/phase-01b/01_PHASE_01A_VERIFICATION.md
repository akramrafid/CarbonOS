# 01 — Phase 01A Verification & Gap Closure Report

**Branch:** `upgrade/carbonos-v3-phase-01b` (branched from `origin/upgrade/carbonos-v3-phase-01a` @ `c5cc258c3c01cec680414c2a08e97428e933b543`)  
**Audited Phase 01A HEAD:** `c5cc258c3c01cec680414c2a08e97428e933b543`  
**Phase 01B Remediation Commit:** `13bebf8ddeeccb9f254bf17f615ac3218437d9ad`

---

## 1. Remote Git & GitHub Actions Verification on Phase 01A (`c5cc258`)

Verified via `git ls-remote --heads origin` and `gh run list --branch upgrade/carbonos-v3-phase-01a` (full JSON and failed job logs stored in `docs/carbonos-v3/phase-01b/logs/gh-actions-phase01a.json`, `gh-run-47990256961*.{json,log}`, `gh-run-47990256879*.{json,log}`).

| Workflow | Run ID | URL | Associated SHA | Job | Conclusion | Failure Root Cause |
|---|---|---|---|---|---|---|
| `frontend-quality` | `47990256961` | https://github.com/akramrafid/CarbonOS/actions/runs/47990256961 | `c5cc258c3c01cec680414c2a08e97428e933b543` | `static-and-build` (`147220518447`) | **failure** | `python -m orchestrator.cli frontend-check --area all` failed with 2 blocking `source-heuristics` findings: `src/app/layout.jsx` (`dangerouslySetInnerHTML`) and `src/components/BrandLogo.jsx` (raw hex literals `#2A603C`/`#FFFFFF` in JSDoc comments). |
| `esg-ci` | `47990256879` | https://github.com/akramrafid/CarbonOS/actions/runs/47990256879 | `c5cc258c3c01cec680414c2a08e97428e933b543` | `django-backend` (`147220518330`) | **success** | Passed (28 Django tests green). |
| `esg-ci` | `47990256879` | https://github.com/akramrafid/CarbonOS/actions/runs/47990256879/job/147220518446 | `c5cc258c3c01cec680414c2a08e97428e933b543` | `backend` | **failure** | Two genuine defects in `ESG tests (SQLite)`: (1) `tests/test_esg_ocr_pipeline.py:22` `ModuleNotFoundError: No module named 'pypdf'` (missing from `inference/requirements-esg-dev.txt`/`requirements-ci.txt`); (2) `tests/test_esg_ocr_smoke.py:72` `AssertionError` because `inference/esg_rag/ocr.py` returned Tesseract word bounding boxes in upscaled `preprocess_image_for_ocr` pixel coordinates instead of scaling them back to original image dimensions. |
| `esg-ci` | `47990256879` | https://github.com/akramrafid/CarbonOS/actions/runs/47990256879/job/147220518402 | `c5cc258c3c01cec680414c2a08e97428e933b543` | `frontend` | **failure** | `npx playwright install --with-deps chromium` failed on GitHub's newly upgraded `ubuntu-latest` (`ubuntu26.04-x64`), which Playwright `1.56.1` does not recognize. |
| `esg-ci` | `47990256879` | https://github.com/akramrafid/CarbonOS/actions/runs/47990256879/job/147220518185 | `c5cc258c3c01cec680414c2a08e97428e933b543` | `mutation` | **failure** | `tests/test_esg_accounting.py:68` resolved `../inference/esg_rag/bill_profiles/parameters.yaml` relative to `tests/`, which failed inside `mutmut`'s isolated temp workspace where `inference/` is copied to `src/`. |

---

## 2. Phase 01B Remediations for All 5 CI Failure Causes (`13bebf8`)

1. **`frontend-check --area all` (`src/app/layout.jsx`, `public/theme-init.js`, `src/components/BrandLogo.jsx`):**
   - Extracted the pre-paint theme initialization script into `public/theme-init.js` and loaded it via Next.js `<Script src="/theme-init.js" strategy="beforeInteractive" />` (zero `dangerouslySetInnerHTML`, zero `@next/next/no-sync-scripts` lint errors).
   - Updated `BrandLogo.jsx` JSDoc comments to reference semantic design tokens instead of raw hex literals.
   - Verified `python3 -m orchestrator.cli frontend-check --area all` passes **100% `[OK]`**.
2. **Missing `pypdf` test dependency (`inference/requirements-esg-dev.txt`):**
   - Added `pypdf>=4.0.0` to `inference/requirements-esg-dev.txt` (inherited by `inference/requirements-ci.txt`).
3. **OCR bounding-box coordinate rescaling (`inference/esg_rag/ocr.py` + `tests/test_esg_ocr_pipeline.py`):**
   - Added `_extract_scaled_words(data, processed_size, target_size)` to rescale Tesseract word bounding boxes from upscaled `processed_img.size` back to `original_size` (`image.width`/`image.height` and rendered PDF page dimensions) while preserving `0 <= x0 < x1 <= width` and `0 <= y0 < y1 <= height`.
   - Added deterministic unit test `test_extract_scaled_words_maps_upscaled_boxes_into_original_bounds` without weakening `test_esg_ocr_smoke.py:72`.
4. **Playwright runner image compatibility (`.github/workflows/esg-ci.yml`, `.github/workflows/frontend-quality.yml`):**
   - Pinned both Playwright-executing jobs (`esg-ci.frontend` and `frontend-quality.static-and-build`) to `runs-on: ubuntu-24.04`.
5. **Mutation workspace path resolution (`tests/test_esg_accounting.py`):**
   - Replaced relative `../inference/esg_rag/bill_profiles/parameters.yaml` lookup with `bp.PROFILE_DIR / "parameters.yaml"`, resolving accurately in both repository and `mutmut` `src/` workspaces.

---

## 3. Authentication & Evidence Authorization Test Integrity Audit

### `tests/test_esg_evidence_links.py` (vs `origin/Asif` `d4545ac`)
- **Diff status:** `0` lines modified relative to `d4545ac`.
- **Verified assertions:** Empty visibility configuration fails closed; own and matching shared sources remain unreviewed draft references; unknown, foreign-tenant, and misowned document IDs create zero activity records, metrics, or audit entries.

### `tests/js/esgAuth.test.mjs` (vs `origin/Asif` `375ecf2`)
- **Audit finding:** Phase 01A's adaptation preserved tenant/session expiry, sign-out isolation, 403 propagation, and network retry tests, **but dropped two genuine regression safeguards** from `375ecf2`:
  1. Single-flight deduplication (`Promise.all([requestDemoSession(), requestDemoSession()])` must issue only 1 `fetch`).
  2. Malformed remote demo session rejection (`{ is_demo: true }` missing `access_token`/`tenant_id` must fail closed with HTTP `502` without persisting invalid session state).
- **Phase 01B fix (`13bebf8`):**
  - Restored `pendingDemoSession` single-flight deduplication and strict `access_token` + `tenant_id` `502` validation in `src/lib/esgAuth.js`.
  - Restored both assertions in `tests/js/esgAuth.test.mjs` and added explicit regression coverage verifying `401`, `403`, `429`, and `503` responses NEVER silently fall back to an offline demo session (`6/6` tests passing).
