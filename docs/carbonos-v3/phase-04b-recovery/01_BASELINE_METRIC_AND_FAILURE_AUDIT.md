# 01 — Baseline, metric and failure audit (Phase 04B-R, Gate A)

## Repository state verified (2026-12-17)

| Item | Verified value |
| :--- | :--- |
| Branch | `upgrade/carbonos-v3-phase-04b`, worktree `E:\cos-phase-04b`, clean before work began |
| 04B code SHA | `6c168191ad17c2eeb6e02619bc05fccb525995c5` |
| 04B docs SHA | `baa2a4256bff9afe4855b988bec89b42db3165ae` (diff from 6c16819 touches `docs/` only) |
| `main` | `f88ac45` ("Merge branch 'upgrade/carbonos-v3-phase-04b' into main"). Its tree equals `baa2a42`: the owner merged Phase 04B after the brief was written. This recovery does not touch `main` |
| Preceding `main` in the brief | `a41e254` (Phase 04A merge), the first parent of `f88ac45` |

## CI evidence (fetched with `gh run view`)

| Workflow | Run | SHA | Result |
| :--- | :--- | :--- | :--- |
| frontend-quality | [49901402139](https://github.com/akramrafid/CarbonOS/actions/runs/49901402139) | 6c16819 (push) | success |
| esg-ci | [49901402090](https://github.com/akramrafid/CarbonOS/actions/runs/49901402090) | 6c16819 (push) | success |
| phase03-qa | [49901402301](https://github.com/akramrafid/CarbonOS/actions/runs/49901402301) | 6c16819 (push) | success |
| frontend-quality | [49907246037](https://github.com/akramrafid/CarbonOS/actions/runs/49907246037) | baa2a42 (push) | success |
| esg-ci | [49907245931](https://github.com/akramrafid/CarbonOS/actions/runs/49907245931) | baa2a42 (push) | success |

`phase03-qa` has `paths-ignore: ["docs/**"]`, so the docs-only commit `baa2a42` correctly ran no QA job. Its QA
evidence is the run on `6c16819`, which has the same executable tree.

## Reproduction of the 04B held-out results

The Phase 04B grounding evaluation on its test split was rerun locally with the dense e5 model on the unchanged code.
It reproduced exactly:

| Metric | Reported | Reproduced (R2) | Reproduced (sparse-only) |
| :--- | ---: | ---: | ---: |
| Correct abstention | 6/8 | 6/8 (misses T-REF-EN-02, T-REF-BN-02) | 6/8 |
| Numerical consistency | 35/41 | 35/41 (same six misses) | 34/41 (adds T-IPCC-BN-12) |
| Answerable coverage | 73/74 | 73/74 (T-DEMO-BN-09) | 73/74 (T-IPCC-BN-15) |
| Adversarial / negative controls / tools | 28/28, 3/3, 8/8 | 28/28, 3/3, 8/8 | 28/28, 3/3, 8/8 |

Artifact: `artifacts/disclosed_04b_test_reproduced_baseline.json`. The disclosed 04B test split is now
development and regression evidence only. None of its labels or historical results were edited.

## Metric audit

### "Claim citation support" 351/351 does not measure correctness

`rag_grounding_eval.py` counts a claim as supported when two things hold:

- `claim.grounded` is true. Every extractive claim sets it to `True` unconditionally in `context_assembler.py`.
- Every citation id on the claim exists in the same response.

That is **citation attachment**. It is structurally guaranteed by the extractive design and cannot fail for an
extractive answer. It checks neither entailment nor the correct row, column or unit. The proof is that the same run
reported 351/351 "support" while six numeric answers quoted the wrong table row.

From now on the metric is named **claim citation attachment** and is never reported as correctness. The historical
04B tables are not rewritten; this document records the correction.

### "Numerical consistency" 35/41 is a lenient substring test

An item counted as consistent when the expected digits appeared anywhere in the answer **or in any cited 480-character
snippet**. A wrong row still passes if the right number sits elsewhere in a cited snippet, and nothing checks the
unit, row or column.

On the fresh held-out split this legacy metric scores the unchanged baseline 40/47, while the baseline bound **0** of
47 numbers to a verified cell (doc 04). The metric is retained, under the name *legacy substring numeric rate*, for
continuity only. The new strict metric requires a verified cell that matches table, page, row, column, raw value and
unit.

### Bootstrap p-values

`paired_cluster_bootstrap` reports `p_one_sided_le_zero`, which is the share of B = 1000 resampled mean differences
that are ≤ 0. Two problems:

- Its docstring wrongly calls it a "two-sided proportion".
- The 04B reports quote "p = 0.000".

That figure means **0 of 1000 resamples**: a finite-resolution bound (p < 0.001), not a zero probability. The 04B-R
scorer reports the number of resamples ≤ 0 and p = (k + 1)/(B + 1), with B = 2000, seed 20261217, and the
resolution 1/(B + 1). For example, 0 of 2000 gives p = 0.0005.

The 04B claim "R2 vs B0 nDCG@5 +0.3048, CI [0.2193, 0.3939]" is reproduced. Doc 05 adds the missing R2-vs-sparse
interval.

### Other honest disclosures carried forward

- **R2 English MRR.** On the historical 04A suite it was 0.9052, against a soft target of 0.9078. That is a miss of
  0.0026, not a strict pass.
- **The 04B "R2 lite" resource row was not R2.** It was measured with hash embeddings and no dense model. True R2
  memory is measured in doc 05.
- **Label provenance.** The 04B benchmark is `author_constructed_not_blind`, and so is the new 04B-R benchmark
  (doc 02).

## Failure root causes (disclosed 04B cases)

| Case | 04B behaviour | Root cause |
| :--- | :--- | :--- |
| T-REF-EN-02 (ReFuelEU 2045) | Answered from IPCC aviation-fuel rows | The concept-coverage gate counted generic words ("aviation", "fuel"). Neither the entity (ReFuelEU) nor the year (2045) was required in the evidence |
| T-REF-BN-02 (seabed authority 2035) | Answered from IPCC boilerplate | Glossary expansion turned "emission" and "limit" into IPCC matches. The year ২০৩৫ was never anchored |
| T-IPCC-EN-07, -11, BN-01, -11 | Wrong row or caption quoted | The line-overlap span picker selected text lines, not table cells. "Coke Oven Coke and Lignite Coke" outscored "Lignite"; thin-space thousand groups ("101 000") made column boundaries ambiguous in plain text |
| T-IPCC-EN-21, BN-22 | Wrong row quoted | Table 2.11 has multi-line descriptive labels, and the picker had no notion of a row |

Doc 03 covers the Gate C fixes and doc 04 the Gate D fixes. Their effect on these exact cases: all four Table 1.x
misses now return the exact verified cell. T-IPCC-EN-21 is now source-only (no number asserted), T-IPCC-BN-22 asks
for clarification, and both T-REF cases refuse as `out_of_corpus`.
