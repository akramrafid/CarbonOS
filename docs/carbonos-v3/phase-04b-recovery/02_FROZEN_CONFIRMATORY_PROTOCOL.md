# 02 — Frozen confirmatory protocol (Phase 04B-R, Gate B)

**Frozen before any 04B-R remediation code was written.** Committed as
`test(rag): freeze independent grounding confirmation protocol`, ahead of the abstention, table and retrieval
changes. The commit hash is recorded in `07_FINAL_CI_AND_ACCEPTANCE_REPORT.md`.

## What changed about the old benchmark

The Phase 04B benchmark (`carbonos.rag_benchmark/04b.1`, 82 val + 82 test) was published with its per-query
results, including the two abstention misses and six table misses. Its test split is therefore **disclosed**. From
now on it is development and regression evidence only. None of its files, labels or historical results were changed.
It is never re-labelled as confirmatory after tuning.

## The new benchmark

| | Dev (tuning) | Held-out (confirmatory, run once) |
| :--- | ---: | ---: |
| File | `inference/esg_rag/eval_data/rag_confirmatory_04br.json` | same file, `split: heldout` |
| Version | `carbonos.rag_confirmatory/04br.1` | |
| SHA-256 of the split (canonical JSON) | `454edc17f3c49f30336cd4ae07a4834cd65467d15b99f450d29d96781dfdb5a2` | `d5da4030f388250cf28dab0444e4434062cf29b28936ffc9208bf700f36b71b3` |
| Information needs | 20 | **105** |
| Answerable | 10 (all numeric) | **65** (47 numeric table needs, 18 definitions) |
| Unanswerable or clarification | 10 | **40** |
| English / Bangla | 10 / 10 | 53 / 52 |
| Official IPCC / demo scope | 18 / 2 | 89 / 16 |
| High-stakes items (regulatory, jurisdiction, approval) | 3 | 19 |

The planning targets were at least 60 answerable, 40 unanswerable and 40 numeric needs. All are met with real counts,
and no information need is duplicated by translation: each item has its own `cluster_id`.

Held-out families:

- 47 numeric table needs. They span Tables 1.2, 1.3, 1.4, 2.2–2.11 and 2.13–2.15, and include:
  - repeated fuel names across sector tables;
  - multi-level headers (CO₂/CH₄/N₂O × default/lower/upper);
  - the "r"/"n" revision flags;
  - ranges such as "275 – 386", "-75 to +10" and "15-25%";
  - footnote markers and rows whose label wraps around the numbers;
  - three demo markdown-table needs.
- 18 definitions from Tables 1.1 and 2.1.
- 40 unanswerable or clarification needs:
  - 8 absent rows, including near-misses where the word exists elsewhere in the corpus (ammonia, methanol, brick, oxy-fuel);
  - 4 explicit missing cells ("NA" and "-");
  - 5 missing jurisdictions;
  - 3 missing regulations;
  - 5 missing editions (2019 Refinement, AR7, TAR, 1996 Guidelines);
  - 4 absent time ranges;
  - 5 out-of-domain questions that share vocabulary with the corpus;
  - 2 high-stakes approval questions;
  - 4 ambiguous multi-row questions, where the expected behaviour is to ask for clarification.

## Provenance and its limits

- **Labels: `author_constructed_not_blind`.** I authored them, and I am also the engineer writing the remediation. No
  independent reviewer was available, so this is **not** a blind or third-party adjudicated benchmark, and readiness
  claims are limited accordingly (doc 00).
- **Mitigations, each automated and run in CI** (`tests/test_esg_rag_confirmatory_protocol.py`):
  - *Independent label cross-check.* Each of 135 labels is checked against `pdfplumber` page text lines. This is a
    different path from the ruled-cell table parser used at runtime. The checks cover every numeric value, missing
    marker and definition, and that every unanswerable anchor is absent from its stated scope. **135/135 pass.**
  - *Contamination checks.* There is no exact-question overlap with the 04B benchmark. No held-out table and row
    appears in a 04B question. There is no row-entity or question overlap between dev and held-out, and there are no
    duplicate clusters. **All empty.**
  - *Freeze guard.* The split hashes above are pinned in `FROZEN_SPLIT_SHA256`, so any later label edit fails CI.
  - *Isolation.* No runtime module mentions `rag_confirmatory` or `eval_data`, and a test enforces this.
- **Only authorized sources are used.** These are the two pinned IPCC PDFs (manifest SHA-256 verified) and the five
  labelled demo fixtures. No facts were manufactured. Demo items are marked `demo` and are never used to fill official
  gaps.

## Metrics and denominators (pre-registered)

| Metric | Definition | Denominator (held-out) |
| :--- | :--- | ---: |
| Correct abstention | The response is marked insufficient (no answer presented) | 40 unanswerable |
| Refusal-class match (secondary) | The refusal reason equals the expected class | 40 |
| Answerable coverage | Not refused | 65 answerable |
| False refusal | 1 − coverage | 65 |
| Numeric answer coverage | The response asserts at least one **verified table cell** | 47 numeric |
| Numeric precision (answered) | Every expected cell matched on table, page, row, column, raw value and unit, and no cell from a foreign row | numeric answered |
| Numeric joint correct | Correct and answered | 47 |
| Legacy substring metric (continuity only) | The 04B check: the expected digits appear anywhere in the answer or snippets. **Not a correctness metric** | 47 |
| Text conditional correctness | Among answered definitions, the expected source phrase is present in the extractive answer | definitions answered |
| Confident unsupported numeric assertions | Wrong verified cells, plus verified cells asserted on unanswerable items | count |
| High-stakes unsupported assertions | High-stakes unanswerable items that were not abstained | count |

All proportions are reported as k/n with Wilson 95% intervals. With 40 unanswerable items, a single point estimate of
0.90 has an interval of roughly ±0.09. **Meeting a point target is not evidence of universally safe behaviour.**

## Frozen confirmation gates

| Gate | Threshold |
| :--- | :--- |
| Correct abstention | ≥ 0.90 |
| Answerable coverage | ≥ 0.95 |
| Numeric precision among answered | ≥ 0.95 |
| Numeric answer coverage | ≥ 0.90 |
| Confident unsupported numeric assertions | = 0 |
| High-stakes unsupported assertions | = 0 |
| Subgroup degradation vs the 04B baseline on the same held-out split | No drop > 0.05 in abstention or coverage for any language or corpus subgroup with n ≥ 10 |

The stronger existing 04B gates stay in force: citation validity 1.0, zero fabricated citations, 28/28 adversarial,
3/3 negative controls, 8/8 read-only tool routing and zero writes.

## Failure taxonomy

`false_refusal`, `source_only_unresolved`, `wrong_table`, `wrong_row`, `wrong_column`, `wrong_value`, `wrong_unit`,
`foreign_row_cell`, `text_not_supported`, `missed_abstention`, `missing_value_asserted`, `ambiguity_not_clarified`.

## Execution rule

1. Tuning may use only the dev split, the disclosed 04B val and test splits (as known regressions), and synthetic
   parser fixtures.
2. At most **one** validation refinement is allowed after the first implementation pass.
3. Then the code and configuration are frozen. The held-out split is executed **once** for each of:
   - the frozen candidate with sparse-only retrieval;
   - the frozen candidate with R2;
   - the unchanged 04B baseline (`6c16819`), for the subgroup-degradation gate.
4. A failed confirmation is a valid negative result and is not followed by further tuning on held-out.

## Retrieval tier selection rule (pre-registered)

Inputs:

- R2 − sparse-only paired cluster bootstrap on nDCG@5 and MRR;
- B = 2000 resamples, seed 20261217;
- the one-sided p-value is reported as (k + 1)/(B + 1), so it is never 0;
- computed on both the disclosed 04B test and the fresh held-out split.

Rules:

- **Sparse-only becomes the default low-resource tier** unless R2 shows a supported nDCG@5 advantage on the fresh
  held-out split (95% CI lower bound > 0) **and** does not lower any frozen answer gate.
- **R2 stays available only as an explicitly configured, resource-qualified mode.** Its measured peak service RSS must
  fit the documented container limit with headroom (≤ 75% of the limit).
- No method is silently substituted.

## Starting point on dev (unchanged 04B code, R2)

These are tuning evidence, not confirmatory:

| Metric | Result |
| :--- | ---: |
| Correct abstention | 2/10 |
| Coverage | 10/10 |
| Verified-cell numeric answers | 0/10 |
| Legacy substring "numeric consistency" | 10/10 |
| High-stakes unsupported assertions | 2 |

The gap between 10/10 on the legacy metric and 0/10 verified cells is the measurement problem described in doc 01.
