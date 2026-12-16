# Phase 04B — Full Regression Suite and Exact-SHA Remote CI Verification (Gate K)

## 1. Exact-SHA Remote CI Execution History on `origin/upgrade/carbonos-v3-phase-04b`

Every remote CI run executed during Phase 04B is disclosed transparently — including intermediate diagnostic failures that were fixed cleanly before final green convergence:

| Push / Commit SHA | Workflow | Run ID & URL | Conclusion | Transparent Notes |
| --- | --- | --- | --- | --- |
| `b42d9ad167d1c41cd0bdb91c11e142ed6cc764d5` (Push 1) | `frontend-quality` | [`49891553877`](https://github.com/akramrafid/CarbonOS/actions/runs/49891553877) | `success` | All static/lint/type/contrast/JS/build/smoke checks green |
| `b42d9ad167d1c41cd0bdb91c11e142ed6cc764d5` (Push 1) | `esg-ci` | [`49891554222`](https://github.com/akramrafid/CarbonOS/actions/runs/49891554222) | `failure` | `backend`, `django-backend`, `mutation`, and `434` existing E2E passed; 3 new `phase04b-copilot-rag.spec.ts` runs exposed missing `pypdf` under minimal `requirements-esg.txt` -> fixed via `pdfplumber` fallback in `24e20b8`. |
| `24e20b8c310f924b533ef8ee910fd3cefeff8221` (Push 1b) | `frontend-quality` | [`49895840503`](https://github.com/akramrafid/CarbonOS/actions/runs/49895840503) | `success` | Green |
| `24e20b8c310f924b533ef8ee910fd3cefeff8221` (Push 1b) | `phase03-qa` | [`49895840667`](https://github.com/akramrafid/CarbonOS/actions/runs/49895840667) | `success` | Green (`36` axe / `0` violations, `39/3` Firefox+WebKit, `36` Lighthouse runs) |
| `24e20b8c310f924b533ef8ee910fd3cefeff8221` (Push 1b) | `esg-ci` | [`49895840735`](https://github.com/akramrafid/CarbonOS/actions/runs/49895840735) | `failure` | `frontend` (`437/13` E2E!), `django-backend` (`28`), `mutation` (`81.93%`) all green; `backend` hit Docker Hub anonymous `429 Too Many Requests` pulling `postgres:16` during container init -> fixed via official AWS Public ECR mirror `public.ecr.aws/docker/library/postgres:16` in `6c16819`. |
| **`6c168191ad17c2eeb6e02619bc05fccb525995c5` (Final Code SHA)** | **`frontend-quality`** | [**`49901402139`**](https://github.com/akramrafid/CarbonOS/actions/runs/49901402139) | **`completed / success`** | **100% green, first attempt (`1m45s`)** |
| **`6c168191ad17c2eeb6e02619bc05fccb525995c5` (Final Code SHA)** | **`esg-ci`** | [**`49901402090`**](https://github.com/akramrafid/CarbonOS/actions/runs/49901402090) | **`completed / success`** | **All 4 jobs (`backend`, `django-backend`, `frontend`, `mutation`) 100% green, first attempt (`12m48s`)** |
| **`6c168191ad17c2eeb6e02619bc05fccb525995c5` (Final Code SHA)** | **`phase03-qa`** | [**`49901402301`**](https://github.com/akramrafid/CarbonOS/actions/runs/49901402301) | **`completed / success`** | **100% green, first attempt (`25m37s`, all 17 steps)** |

> **Docs-Only Final Commit Provenance (Push 2):** The final documentation commit adds ONLY inert files under `docs/carbonos-v3/phase-04b/**` (`git diff --name-only 6c168191..HEAD` contains zero code/test/config files). Per `.github/workflows/phase03-qa.yml` (`paths-ignore: ["docs/**"]`), `phase03-qa` intentionally skips on docs-only commits and binds to exact code SHA `6c168191ad17c2eeb6e02619bc05fccb525995c5` ([run `49901402301`](https://github.com/akramrafid/CarbonOS/actions/runs/49901402301)), while `frontend-quality` and `esg-ci` run and pass on the final docs HEAD (run IDs recorded in the final response).

---

## 2. Independent Per-Suite Regression Comparison (Exact SHA `6c168191...` vs. Phase 04A Baseline)

Each suite is preserved independently and **never summed across overlapping runs**:

| Independent Suite / Gate | Workflow & Job | Phase 04A Baseline | Phase 04B (`6c168191...`) | Delta & Explanation |
| --- | --- | --- | --- | --- |
| Frontend Design Contract (`frontend-check --area all`) | `frontend-quality` (`49901402139`) | All `[OK]` | **All `[OK]`** | Preserved |
| `env:check` + `audit:deps` + `eslint` + `typecheck` + `check:colors` + `check:contrast` | `frontend-quality` (`49901402139`) & `esg-ci / frontend` | Pass (`0` vulns, `74` WCAG pairs) | **Pass (`0` vulns, `74` WCAG pairs)** | Preserved |
| JavaScript unit & regression tests (`npm test`) | `frontend-quality` & `esg-ci / frontend` | `221` passed | **`224` passed (`0` failed, `0` skipped)** | `+3` new Phase 04B Copilot contract & EN/BN parity tests (`copilotPhase04b.test.mjs`) |
| Local production browser smoke & axe baseline | `frontend-quality` (`49901402139`) | `3` passed | **`3` passed** (`18.9s`) | Preserved |
| Primary Chromium E2E (`desktop`, `tablet`, `mobile` Chromium) | `esg-ci / frontend` (`153789140752`) | `434` passed, `13` skipped | **`437` passed, `13` skipped** (`450` total, `11.3m`) | `+3` new Phase 04B Copilot E2E runs (`phase04b-copilot-rag.spec.ts` × 3 viewports); skip inventory unchanged (`13`) |
| Firefox & WebKit cross-browser E2E subset | `phase03-qa` (`153789142127`) | `39` passed, `3` skipped | **`39` passed, `3` skipped** (`2.4m`) | Exact match (`3` skips unchanged) |
| `axe-core` WCAG 2.0/2.1/2.2 A + AA audits | `phase03-qa` (`153789142127`) | `36` audits, `0` violations | **`36` audits (`26` EN + `10` BN), `0` violations** | Includes `/platform/esg?section=copilot` in EN & BN, dark & light |
| Responsive screenshots (`7` viewports EN + `2` BN) | `phase03-qa` (`153789142127`) | `202` captures, `0` overflow | **`202` captures (`182` EN + `20` BN), `0` overflow** | Exact match |
| Lighthouse 36-run lab matrix (`3` runs × `6` routes × `2` profiles) | `phase03-qa` (`153789142127`) | `36` runs | **`36` runs** (full table in Doc 13) | Desktop all `>= 97`; Public/Geospatial/Marketplace mobile `94–99`; `/platform/esg` mobile `85 / 4006 ms` (`TBT 159 ms` runner note in Doc 13) |
| Orchestrator unit tests (`tests.test_orchestrator`) | `esg-ci / backend` (`153789141804`) | `35` passed | **`35` passed** (`0.139s`) | Exact match |
| ESG tests — SQLite (`test_esg*.py`) | `esg-ci / backend` (`153789141804`) | `395` passed, `4` skipped | **`411` passed, `4` skipped** (`415` total, `107.4s`) | `+16` new Phase 04B Python tests (`7` corpus + `4` retrieval/eval + `5` tools/security); identical `4` skips |
| Local Tesseract OCR smoke (`ESG_REQUIRE_OCR=1`, `ben+eng`) | `esg-ci / backend` (`153789141804`) | Pass | **Pass (`OK`)** | Preserved |
| Document intelligence offline benchmark smoke (Phase 04A) | `esg-ci / backend` (`153789141804`) | Pass | **Pass (`OK`)** | Preserved |
| **Phase 04B RAG offline benchmark & security smoke (NEW)** | `esg-ci / backend` (`153789141804`) | N/A | **Pass (`OK`, `28/28` adv, `0` leaks/unauth)** | Deterministic `--hash-only` CI smoke (zero secrets/API calls) |
| Bangladesh grid factor tests (`test_bd_grid*.py`) | `esg-ci / backend` (`153789141804`) | `16` passed | **`16` passed** | Exact match |
| dMRV tests (`test_dmrv*.py`) | `esg-ci / backend` (`153789141804`) | `68` passed, `3` skipped | **`68` passed, `3` skipped** (`71` total, `10.6s`) | Exact match (`3` live-credential skips unchanged) |
| Mandatory 7 security & scientific regression modules | `esg-ci / backend` (`153789141804`) | `37` passed | **`37` passed** (`4+12+3+4+5+5+4`) | Exact match (`0` skipped) |
| ESG tests — PostgreSQL 16 + Alembic (`test_esg*.py`) | `esg-ci / backend` (`153789141804`) | `397` passed, `2` skipped | **`413` passed, `2` skipped** (`415` total, `107.0s`) | `+16` new Phase 04B Python tests; identical `2` skips |
| Migrations match models (`alembic check` ESG + Carbon) | `esg-ci / backend` (`153789141804`) | Clean | **`No new upgrade operations detected.`** | Exact match |
| Django backend (`farmers_ai` & `national_registry_bridge`) | `esg-ci / django-backend` (`153789141328`) | `28` passed | **`28` passed** (`4.30s`) | Exact match |
| Mutation testing (`mutmut` on `accounting.py`, `>= 80%`) | `esg-ci / mutation` (`153789141287`) | `81.93%` (`>= 80%`) | **`81.93%`** (`1,938` killed + `3` timeout / `2,369` total, `428` survived, `0` suspicious) | Exact match to baseline |

---

## 3. Preserved Skip Inventory & Non-Tested Boundaries

- **Unchanged Skips:**
  - `13` Chromium E2E skips & `3` Firefox/WebKit skips: pre-existing environment-gated / viewport-specific E2E skips from Phase 03/04A (zero new skips added by Phase 04B).
  - `4` SQLite ESG skips (`2` PostgreSQL-specific concurrency/migration tests + `2` live/optional external-key checks) and `2` PostgreSQL ESG skips (identical to Phase 04A).
  - `3` dMRV live-credential skips (require production Copernicus CDSE / Earthdata credentials; Blocker `B-07`).
- **Distinct Manual QA Boundaries (Not Claimed as Tested):**
  - Physical macOS/iOS Safari (Playwright WebKit is not physical Safari).
  - Manual NVDA / VoiceOver / JAWS screen-reader testing (`axe-core` catches automated WCAG rules only).
  - Production Real User Monitoring (RUM) field Core Web Vitals.

---

## 4. Commit List on `upgrade/carbonos-v3-phase-04b` (Code Commits)

1. `ceea28ce5e4142d8128c4695fb8351b5fef7aadf` — `feat(rag): establish versioned corpus and retrieval contracts`
2. `7ab83a330db498b9e5c221e535ce1db4c0d2c784` — `feat(rag): implement bounded hybrid retrieval and reranking`
3. `807a36f887d050e972c9980a3e9ce7ee8940a33b` — `feat(copilot): enforce cited advisory responses and read-only tools`
4. `6945d0a636df69afad0e9f52fb7bf57ce1c2c503` — `test(rag): freeze bilingual retrieval and grounding evaluation`
5. `b42d9ad167d1c41cd0bdb91c11e142ed6cc764d5` — `test(security): verify corpus and tool isolation`
6. `24e20b8c310f924b533ef8ee910fd3cefeff8221` — `fix(rag): fall back to pdfplumber when pypdf is absent in minimal runtime`
7. `6c168191ad17c2eeb6e02619bc05fccb525995c5` — `ci(esg): pull official postgres:16 from AWS Public ECR mirror`
8. *(Push 2 — final docs-only commit touching strictly `docs/carbonos-v3/phase-04b/**`)*
