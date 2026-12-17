# 07 — Final CI and acceptance report (Phase 04B-R)

## Commits on `upgrade/carbonos-v3-phase-04b`

All commits come after `baa2a42`. There were no force-pushes and `main` is untouched.

| SHA | Commit |
| :--- | :--- |
| `4c67466` | test(rag): freeze independent grounding confirmation protocol (pushed **before** any fix) |
| `0888b07` | fix(rag): enforce entity-aware evidence sufficiency and bind numbers to verified table cells (frozen candidate; held-out executed once on this) |
| `1fb9f72` | perf(rag): verify low-memory retrieval deployment profile |
| `2233613` | feat(copilot): show verified cell provenance, numeric status and refusal reasons |
| *final code SHA* | ci(qa): record Lighthouse benchmarkIndex; docs(phase-04b-recovery) evidence (see the CI table below) |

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

## Remote CI on the final SHA

See the table appended at the end of this document after the push. It records the exact SHA, run URLs and
conclusions. A pending or failed check is reported as such and never as passed.

## Acceptance decision

| Dimension | Classification | Basis |
| :--- | :--- | :--- |
| **Engineering** | **PASS, subject to green CI on the final SHA** | Required workflows run unchanged, with no skips added and no gates weakened. Read-only, tenant and scientific behaviour verified (28/28, 3/3, 8/8, ledger value hashes unchanged). Original guards met: 04B false-refusal ≤ 0.10 still holds at 0.081 on the disclosed test, and the interim performance guard holds on re-measurement (doc 06) |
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
