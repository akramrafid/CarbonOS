# 07 — Final CI and acceptance report (Phase 04B-R)

## Commits on `upgrade/carbonos-v3-phase-04b`

All commits come after `baa2a42`. There were no force-pushes and `main` is untouched.

| SHA | Commit |
| :--- | :--- |
| `4c67466` | test(rag): freeze independent grounding confirmation protocol (pushed **before** any fix) |
| `0888b07` | fix(rag): enforce entity-aware evidence sufficiency and bind numbers to verified table cells (frozen candidate; held-out executed once on this) |
| `1fb9f72` | perf(rag): verify low-memory retrieval deployment profile |
| `2233613` | feat(copilot): show verified cell provenance, numeric status and refusal reasons |
| `30f028b` | ci(qa): record Lighthouse benchmarkIndex per run |
| `030b822` | docs(phase-04br): publish confirmatory results and readiness decision |
| `a825856` | docs(phase-04br): record exact-SHA CI results (superseded by the record below) |
| `7cf046d` | fix(rag): keep Copilot readiness from building the retrieval index. **Final code SHA** |
| *next commit* | docs(phase-04br): record final exact-SHA CI results (docs only) |

## Local verification (Windows, Python 3.13.1, Node 22)

| Check | Result |
| :--- | :--- |
| ESG Python suite (`test_esg*.py`, SQLite) | **454 passed, 4 skipped** (04B: 411/4; the skips are unchanged and pre-existing) |
| Orchestrator | 35 passed |
| Mandatory security and scientific modules | 6/7 locally (33 tests). `test_db_ownership_enforcement` needs Django and Alembic in one environment, which only CI has |
| New 04B-R tests | Protocol 8/8, table and anchors 23/23, grounding security 8/8 |
| JS unit tests | **226 passed** (224 + 2 new) |
| Lint / typecheck | 0 errors (277 pre-existing warnings; none added) / pass |
| Colour tokens / WCAG contrast | pass / pass (74 pairs) |
| Production build | pass |
| Disclosed 04B regression (final candidate) | val: coverage 74/74, abstention 8/8. test: coverage 68/74, abstention 8/8. 28/28 adversarial, 3/3 controls, 8/8 tools, 0 writes |

## Remote CI on the final code SHA `7cf046d`

Final code SHA: `7cf046dee5357a215271672c9ed5c785dea7b4c5`. All three required workflows completed with **success**
on this exact SHA:

| Workflow | Run | Result |
| :--- | :--- | :--- |
| frontend-quality | [50198481958](https://github.com/akramrafid/CarbonOS/actions/runs/50198481958) | success |
| esg-ci | [50198481990](https://github.com/akramrafid/CarbonOS/actions/runs/50198481990) | success: backend, frontend, django-backend, mutation, static-and-build |
| phase03-qa | [50198482022](https://github.com/akramrafid/CarbonOS/actions/runs/50198482022) | success |

esg-ci on `7cf046d`:

- orchestrator 35;
- ESG on SQLite **454 tests, 4 skipped**;
- OCR 16;
- grid and dMRV 71 (3 skipped);
- **the seven mandatory security and scientific modules 37/37**, including `test_db_ownership_enforcement` 4/4;
- ESG on PostgreSQL with Alembic, **454 tests, 2 skipped**;
- Django 28;
- Chromium E2E **437 passed, 13 skipped, 0 failed, 0 flaky**, identical to the 04B baseline counts;
- mutation score **81.93%** (minimum 80%).

phase03-qa on `7cf046d`:

- axe 36 audits (26 English, 10 Bangla, both themes) with **0 violations**.
- Firefox and WebKit: **39 passed, 3 skipped, 0 flaky**.
- Lighthouse, 3 runs per route; runner `benchmarkIndex` 3,295–3,604. Medians and ranges:

| Route (mobile 4G) | Perf | LCP (ms) | TBT (ms) | CLS |
| :--- | :--- | :--- | :--- | :--- |
| ESG overview | 88 [87–88] | 3,917 [3,895–4,044] | 63 [60–67] | 0 |
| ESG ledger | 88 | 3,915 [3,896–3,916] | 34 [32–35] | 0 |
| ESG evidence | 88 | 3,898 [3,896–3,918] | 35 [32–36] | 0 |
| Homepage | 98 [98–99] | 1,661 | 113 | 0.0005 |
| Carbon monitoring | 100 | 1,210 | 43 | 0 |
| Marketplace | 100 [99–100] | 1,363 | 63 | 0.0121 |

All desktop routes score ≥ 97, with CLS ≤ 0.056.

The interim ESG guard (Perf ≥ 85, LCP ≤ 4.2 s, TBT ≤ 150 ms, CLS ≤ 0.1) is **met on the final SHA**, and so are the
strict homepage, carbon-monitoring and marketplace budgets. The original ESG target of ≤ 2.5 s and ≥ 90 remains
unmet and tracked.

### Earlier runs, including a failure that was fixed and not hidden

- **`030b822`** (runs [50143682173](https://github.com/akramrafid/CarbonOS/actions/runs/50143682173),
  [50143682278](https://github.com/akramrafid/CarbonOS/actions/runs/50143682278) and
  [50143682217](https://github.com/akramrafid/CarbonOS/actions/runs/50143682217)): all three succeeded. However,
  Chromium E2E marked `phase04b-copilot-rag.spec.ts:62` flaky (it passed on retry).
- **`a825856`** (docs only): esg-ci [50163316641](https://github.com/akramrafid/CarbonOS/actions/runs/50163316641)
  **failed**. The same test failed both attempts because the Copilot corpus panel never showed "2/6".
  - **Root cause:** a regression introduced by `1fb9f72`. Its readiness endpoint built the retrieval index (PDF
    ingestion and BM25) on its first call, which under CI E2E load exceeded the panel's 5-second wait.
  - **Fix:** in `7cf046d`, readiness reports the configured tier without building anything.
  - **Guard:** the tier probe test now asserts that a status call does not initialise the index.
  - **Check:** the spec passed locally on a cold API with retries disabled.
  - Nothing was muted, skipped or retried away.
- frontend-quality on `a825856`: success ([50163316637](https://github.com/akramrafid/CarbonOS/actions/runs/50163316637)).

**Docs-only follow-up.** The commit recording this table changes only `docs/`. `phase03-qa` ignores `docs/**`, so its
QA evidence remains the run on `7cf046d`, which has the same executable tree. The results of frontend-quality and
esg-ci on that docs commit are reported to the owner in the final summary.

## Acceptance decision

| Dimension | Classification | Basis |
| :--- | :--- | :--- |
| **Engineering** | **PASS** (all required workflows green on final code SHA `7cf046d`) | Required workflows run unchanged, with no skips added and no gates weakened. Read-only, tenant and scientific behaviour verified (28/28, 3/3, 8/8, ledger value hashes unchanged). Original guards met: 04B false-refusal ≤ 0.10 still holds at 0.081 on the disclosed test, and the interim performance guard holds on re-measurement (doc 06) |
| **Retrieval readiness** | Sparse-only **EVALUATED** on the authorized partial corpus (fresh nDCG@5 0.909, Hit@5 0.985); R2 **resource-qualified opt-in** (≥ about 4 GiB tier); full official corpus **NOT EVALUABLE** | Docs 05 and 02 |
| **Answer readiness** | **NOT PROMOTED** | The fresh pre-registered gates failed: abstention 0.85 (< 0.90), numeric coverage 0.83 (< 0.90), 1 unsupported numeric assertion (edition), 1 high-stakes miss (Bangla entity). Precision of verified numbers was 39/39 and English abstention 18/20, so the failures are specific (Bangla-script entities, edition matching), not general |
| **Production** | **BLOCKED** | External prerequisites (doc 08) |

**Recommended owner decision.** Two options:

- *Option A (recommended).* Keep verified-cell numeric answers enabled as advisory, review-required output with full
  provenance. On the fresh split they had 100% precision when answered. Restrict promotion until a Phase 04B-R2
  confirms the Bangla-entity and edition fixes on a new held-out set.
- *Option B.* Switch numeric answers to source-only until then.

**Phase 04C can begin only after the owner records this decision.** STOP: no Phase 04C work, no merge to `main`, no
deployment.
