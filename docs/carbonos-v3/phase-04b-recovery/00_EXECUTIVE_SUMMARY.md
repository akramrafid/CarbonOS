# 00 — Phase 04B-R executive summary

**Scope.** One bounded recovery cycle on `upgrade/carbonos-v3-phase-04b`:

- one implementation pass and one validation refinement;
- a fresh held-out confirmation executed once;
- no `main` changes, no merge, no deployment, no paid API, no new hosting.

## What was fixed

1. **Measurement honesty (doc 01).**
   - 04B's "claim support 351/351" only measured citation attachment.
   - Its "numerical consistency" was a substring test (it scores the unchanged baseline 40/47 on fresh data while
     the baseline verified **0** numbers).
   - "p = 0.000" means 0 of 1000 resamples.
   - All three are corrected in reporting; history is not rewritten.
2. **Frozen fresh benchmark (doc 02).**
   - 105 held-out needs: 65 answerable including 47 numeric; 40 unanswerable or clarification; 53 EN / 52 BN.
   - Plus 20 dev needs. Hashed and pushed **before** any fix.
   - All 135 labels are machine cross-checked against the PDFs, with zero overlap with the 04B benchmark.
   - Labels are author-constructed and not blind.
3. **Evidence sufficiency (doc 03).**
   - Years, identifiers, jurisdictions and unknown acronyms must appear in the evidence.
   - Distinct reasons: out_of_corpus, absent_evidence, missing_value, ambiguous_question and unavailable_source.
   - Both original abstention failures are fixed.
4. **Verified table cells (doc 04).**
   - Numbers are quoted from SHA-verified ruled cells with table, page, row, column, unit and r/n provenance.
   - Otherwise the answer is a clarification, an explicit missing value, or clearly marked source excerpts.
   - Four of the six original row errors now return exact cells. The other two no longer assert a wrong number.
5. **Deployment tier (doc 05).**
   - Sparse-only is the default: about 0.37 GiB peak RSS, with no torch.
   - R2 is an explicit, resource-qualified opt-in: about 1.85 GiB, which does not fit a 2 GiB plan.
   - On fresh data, R2's nDCG@5 advantage is not statistically supported: +0.022, 95% CI [−0.033, +0.076].
6. **TBT guard (doc 06).**
   - The 159 ms was runner variance: the byte-identical frontend re-measured 56 ms in CI.
   - No optimization was needed, and no threshold was changed.

## Fresh held-out result (single execution, Wilson 95% CI)

| Gate (pre-registered) | Baseline 04B | Frozen candidate | Status |
| :--- | ---: | ---: | :--- |
| Correct abstention ≥ 0.90 | 0.275 | **0.850** [0.709, 0.929] | Not met (EN 18/20, BN 16/20) |
| Answerable coverage ≥ 0.95 | 0.985 | **0.969** | Met |
| Numeric precision among answered ≥ 0.95 | — | **39/39** [0.910, 1.000] | Met |
| Numeric answer coverage ≥ 0.90 | 0/47 | **0.830** | Not met |
| Confident unsupported numeric = 0 | 0 | **1** (edition) | Not met |
| High-stakes unsupported = 0 | **8** | **1** (Bangla entity) | Not met |
| Material subgroup degradation | — | None | Met |

## Decision

- **Engineering:** PASS. All required workflows are green on the final code SHA `7cf046d`: frontend-quality, esg-ci (SQLite 454/4 skips, PostgreSQL 454/2, seven mandatory modules 37/37, Chromium E2E 437/13 skips with 0 flaky, mutation 81.93%) and phase03-qa (axe 36/0, Firefox/WebKit 39/3, ESG mobile Perf 88, LCP ≤ 3.92 s, TBT ≤ 63 ms). An E2E failure on `a825856`, caused by readiness latency from `1fb9f72`, was found and fixed in `7cf046d` (doc 07).
- **Retrieval:** sparse-only evaluated on the partial corpus.
- **Answer readiness:** **NOT PROMOTED.**
- **Production:** **BLOCKED.**

The remaining gaps are specific and documented: Bangla-script entity anchors, edition matching, plural numeric intent
and footnote units.

Recommendation: keep verified-cell answers as advisory output with provenance (Option A in doc 07), and confirm the
fixes in a Phase 04B-R2 on a new held-out set before promotion. **STOP pending owner review**; Phase 04C is a plan
only (doc 08).
