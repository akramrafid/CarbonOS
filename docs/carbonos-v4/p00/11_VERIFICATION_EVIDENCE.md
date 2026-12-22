# 11. Verification evidence

- **Commit tested:** `f88ac45d34230e8a9a778dbf16fd83d9e63aef30`
- **Dates:** 22–23 December 2026
- **Machine:** macOS, Node 25.2.0 (CI uses 22), npm 11.16.0, Python 3.12.6, PostgreSQL 16.14 (local, disposable)
- **Production code changed:** none

## 1. Results

| Area | Result |
|---|---|
| Front end static checks, unit tests, build | Pass |
| ESG service on PostgreSQL | Pass: 415 run, 2 skipped |
| ESG service on SQLite, fresh setup | **1 failure and 1 error** of 415, from a missing test dependency |
| Other Python suites | Pass |
| Browser end-to-end | **434 passed, 3 failed, 13 skipped**; the 3 passed when rerun |
| Dependency audit | npm clean; **Python has known vulnerabilities** |
| Live backend | **Down** during our checks |

## 2. Commands and results

### Front end

| Command | Result |
|---|---|
| `npm ci` | Exit 0 |
| `npm run env:check` | Exit 0 |
| `npm run audit:deps` | Exit 0, 0 vulnerabilities |
| `npm run lint` | Exit 0, 277 warnings |
| `npm run typecheck` | Exit 0; covers only part of the source |
| `npm run check:colors` | Exit 0 |
| `npm run check:contrast` | Exit 0, 74 pairs |
| `python -m orchestrator.cli frontend-check --area all` | Exit 0 |
| `npm test` | 224 of 224 passed |
| `npm run build` | Exit 0, 47 static pages |

### Python

`TRANSFORMERS_NO_TF=1 USE_TF=0` was set for the inference suites.

| Command | Result |
|---|---|
| `python -m unittest tests.test_orchestrator` | 35 passed |
| `python -m unittest discover -s tests -p "test_esg*.py"` (SQLite) | 415 run: 1 failure, 1 error, 4 skipped. Both are in `test_esg_eval_harness`, because `sentence-transformers` is not in `requirements-test.txt`. After installing it, that suite passes |
| The same with `ESG_TEST_DATABASE_URL` set to PostgreSQL | 415 run, 2 skipped, no failure |
| Alembic `check` on PostgreSQL | "No new upgrade operations detected" |
| `… -p "test_bd_grid*.py"` | 16 passed |
| `… -p "test_dmrv*.py"` | 71 run, 4 skipped, no failure. **Side effect:** it rewrote tracked files in `inference/models`; we restored them from Git |
| `… -p "test_tenant_isolation.py"` | 4 passed |
| `… -p "test_carbon_security.py"` | 12 passed |
| `… -p "test_scientific_integrity.py"` | 3 passed |
| `… -p "test_provenance_contract.py"` | 4 passed |
| `… -p "test_phase01b_security_rbac.py"` | 5 passed |
| `… -p "test_p1_p2_institutional.py"` | 5 run, 1 skipped |
| `… -p "test_db_ownership_enforcement.py"` | 4 passed |
| `python backend/manage.py test farmers_ai national_registry_bridge` | 28 passed |

Passing tests do not contradict the defects in [01](01_FULL_SYSTEM_AUDIT.md). The suites do not test those cases.

### Browser

`npx playwright test`, on Chromium at desktop, tablet and phone sizes, against a local production build and local ESG service.

- 450 tests: 434 passed, 3 failed, 13 skipped.
- Failures: farmers-ai heading (tablet), impact heading (phone), and an evidence suggestion test (desktop).
- Rerunning those two files one test at a time gave 105 of 105. We class them as sensitive to timing under load, not as fixed.
- An earlier run failed 441 tests because the pinned Chromium build was missing. It is excluded.

### Lighthouse
Three runs per route on a local build. Real networks and phones will be slower.

| Route | Performance, desktop / mobile | Accessibility | Note |
|---|---|---|---|
| `/` | 100 / 99 | 100 | Mobile LCP 1.66 s |
| `/platform/esg` | 97–98 / 89 | 100 | Mobile LCP 3.76 s |
| `/platform/saas-dashboard` | 82 / 100 | 93 | Desktop layout shift 0.381 |
| `/carbon-monitoring` | 98 / 98–100 | 98 | |
| `/platform/marketplace` | 100 / 98–100 | 98 | |

### Interface measurements
32 routes in five configurations: [`evidence/route_metrics.csv`](evidence/route_metrics.csv). axe was run on desktop light, desktop dark and phone. The first Bangla pass did not switch language, so the phone rows show English; Bangla coverage was measured again by pressing the language control.

### Security tools

| Tool | Result |
|---|---|
| `pip-audit -r inference/requirements-esg.txt` | 15 known vulnerabilities in 3 packages |
| `pip-audit -r inference/requirements.txt` | The same packages, plus chromadb (4) and orjson (4) |
| `pip-audit -r backend/requirements.txt` | None |
| `bandit -r inference backend orchestrator` | 2 high, 7 medium, 79 low |
| Pattern search of Git history for keys | Third-party API keys found; no Google, AWS or GitHub keys, and no private key, matched. This is not a full secret scan |

### Defect reproductions

Run from the repository root:

```bash
python docs/carbonos-v4/p00/evidence/repro/accounting_defects.py
python docs/carbonos-v4/p00/evidence/repro/ledger_defects.py
cp -R inference /tmp/scratch/inference   # the next script may rewrite model files
python docs/carbonos-v4/p00/evidence/repro/mrv_defects.py /tmp/scratch
```

Captured output:

```text
R1 12 monthly lines, one shared factor at 10%   reported 2.89, correct 10.00
R2 energy total                                 reported 100 MWh, expected 140
R3 captive electricity counted as purchased     360 GJ
R4 scope with unknown uncertainty               dropped without a warning
R5 four structural changes of 4%                never triggers, cumulative 16%
L1 lock with a submitted 3,000 t Scope 3 record 201 NOT_INCLUDED
L2 zero-control ownership after calculation     201, 6.173 t locked
L3 control starts 1 July, January bill counted  6172.5 kg
L4 single-actor restatement                     200
L5 audit rows rewritten 12, snapshots 1         rolled back
L6 CBAM, viewer, unlocked run                   VALIDATED_FOR_SUBMISSION, 6109 and 7208 each 6.173 t
L7 same input gives the same audit hash         False
Sundarbans 702, Hill Tracts 504, farmland 368   "net creditable" tCO2e/ha, simulated baseline
```

These scripts pass while the defects exist. P01 and P02 should turn each into a regression test that fails first.

The Django journal issue (C-07) was reproduced with two users in a test database. Its script is not published here.

### Demo service start-up
Three cold starts of `esg_app` in isolated demo mode: 1.1, 0.8 and 0.9 s to ready, 115 MB of memory, and a demo session in under 20 ms. Measured before any copilot query, which loads more.

### Live site
- `https://carbon-os-beta.vercel.app` responded; the home page loaded in about 0.5 s.
- The workspace showed "ESG Workspace Offline" from 5 to 75 seconds after opening.
- `https://carbonos-inference.onrender.com` timed out on every request between 23:19 and 23:55 on 22 December 2026.

## 3. CI

| Commit | Run | Result |
|---|---|---|
| `f88ac45` (`main`) | 49985844893, 49985844927 | Success |
| `a825856` (04B recovery) | 50163316641 | Failed (front end); fixed in `7cf046d` |
| `3c15f32` (04B recovery) | 50202464573 | Success; mutation score 81.93% |

CI for the P00 branch appears on its pull request.

## 4. NOT EVALUATED

| Item | Why | How to verify |
|---|---|---|
| Docker images and Compose | No Docker engine available | Build both images in CI and call `/readyz` |
| Firefox, Safari and real phones | Not installed or available | Playwright on three engines, then a device session |
| Screen readers and full manual keyboard use | Needs a person | Tests A-02 and A-03 in [08](08_END_TO_END_DEMO_TEST_PLAN.md) |
| Load and stress behaviour | No representative environment | 20 and 100 users against a pilot-size server |
| Backup restore | No production database access | Quarterly drill |
| Live satellite providers | No credentials | Contract test with a public location |
| Live language model | No approved provider | Blind test after B-02 |
| Render failure cause | No access to logs | Owner reads logs and memory graph |
| Mutation score on our machine | Long run; CI result used | `esg-ci` mutation job |
| Whether exposed keys still work | We did not use them | Owner checks the provider console |
| Bangla OCR on real bills | No consented bills | Benchmark in P04 |
| 04B recovery quality figures | Read from its report, not rerun | Rerun its evaluation script in P04 |
