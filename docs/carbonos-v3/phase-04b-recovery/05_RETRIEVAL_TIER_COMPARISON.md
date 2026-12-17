# 05 — Retrieval tier comparison and deployment choice (Phase 04B-R, Gate E)

Only existing configurations were compared:

- **B0:** dense e5.
- **Sparse-only:** bilingual BM25.
- **R2:** dense + BM25 RRF plus the 04B feature reranker.

R2 is not a neural cross-encoder. Index version and scopes are identical across all three, and the retrieval code is
unchanged in 04B-R.

## Quality (graded relevance, answerable needs only)

| Split | n | B0 nDCG@5 | Sparse nDCG@5 / MRR / Hit@5 | R2 nDCG@5 / MRR / Hit@5 |
| :--- | ---: | ---: | :--- | :--- |
| Fresh 04B-R held-out | 65 | 0.518 | **0.909 / 0.886 / 0.985** | 0.930 / 0.923 / 0.985 |
| Disclosed 04B test (R2 was selected on 04B val) | 74 | 0.636 | 0.915 / 0.950 / 1.000 | 0.941 / 0.987 / 1.000 |

## Paired cluster bootstrap

Clusters are information needs; B = 2000, seed 20261217, p = (k + 1)/(B + 1).

| Comparison | Split | Δ | 95% CI | Resamples ≤ 0 | One-sided p | Supported? |
| :--- | :--- | ---: | :--- | ---: | ---: | :--- |
| R2 − sparse, nDCG@5 | **Fresh held-out** | +0.0215 | [−0.0325, +0.0764] | 418 / 2000 | 0.209 | **No** |
| R2 − sparse, MRR | Fresh held-out | +0.0370 | [−0.0205, +0.0964] | 194 / 2000 | 0.097 | No |
| R2 − sparse, nDCG@5 | Disclosed 04B test | +0.0257 | [+0.0090, +0.0467] | 0 / 2000 | 0.0005 (resolution 0.0005) | Yes, on the tuning-adjacent split |
| R2 − sparse, MRR | Disclosed 04B test | +0.0360 | [+0.0090, +0.0676] | 5 / 2000 | 0.003 | Yes |
| Sparse − B0, nDCG@5 | Fresh held-out | +0.3906 | [+0.2975, +0.4796] | 0 / 2000 | 0.0005 | Yes |

By language on the fresh split (nDCG@5, sparse vs R2):

- English: 0.940 vs 0.958.
- Bangla: 0.877 vs 0.902.

R2's small advantage is consistent in direction, but **it is not statistically supported on genuinely new needs**.
Answer gates were identical for both tiers on the held-out split (docs 03 and 04).

## Resources

Measured with `python -m esg_rag.rag_resource_benchmark`. Each tier runs in a fresh process with the full FastAPI app,
through the real authenticated `/api/esg/copilot/*` endpoints. The machine was Windows, 16 logical CPUs, Python
3.13.1.

| Measure | Sparse (default) | R2 (opt-in) |
| :--- | ---: | ---: |
| App import (cold) | 3.6 s | 2.5 s |
| First readiness call (index or model load) | 2.3 s | **18.3 s** |
| First numeric answer (includes first table parse) | 0.80 s | 1.83 s |
| RSS after app import / after index | 133 / 154 MiB | 134 / 1,206 MiB |
| RSS after warm-up (table pages parsed) | 362 MiB | 1,836 MiB |
| **Peak RSS, 8 workers × 64 requests** | **371 MiB** | **1,850 MiB** |
| Warm end-to-end p50 / p95 | 13.5 / 50 ms | 38 / 73 ms |
| Concurrent p50 / p95 | 154 / 178 ms | 338 / 410 ms |
| Index rebuild | 2.0 s | 2.9 s |
| Dense runtime imported | none | torch, transformers, sentence_transformers |

Process RSS excludes container and OS overhead and the web tier, and this is a single-machine measurement, not a load
test. Table parsing adds about 200 MiB of transient RSS on first use. The fix would be precomputed table cells at
ingestion, a future change.

**Memory headroom.** The pre-registered limit is ≤ 75% of the container limit.

- A measured 1.85 GiB R2 process does **not** fit a 2 GiB plan: it is about 90% of 2,048 MiB. R2 needs at least about
  2.5 GiB before overhead, so in practice a 4 GiB tier.
- Sparse at 371 MiB fits 512 MiB at 72%, and 1 GiB comfortably.

## Decision, applying the rule pre-registered in doc 02

- **Default tier: sparse-only.** `ESG_COPILOT_RETRIEVAL_TIER=sparse` is the default. It loads no dense model, and
  readiness no longer loads the model just to report status. A test proves no torch, transformers or
  sentence-transformers module is imported while it serves a verified-cell answer.
- **R2: explicit, resource-qualified opt-in** (`ESG_COPILOT_RETRIEVAL_TIER=r2`). If its dense model is unavailable,
  the service serves sparse-only and says so in `retrieval_notice`. Before this change, `ESG_FAST_EMBEDDING`
  silently ran "R2" on hash vectors.
- **Not claimed:** that sparse is scientifically superior to R2, or that R2 is superior on fresh data.
- **Retrieval readiness** is separate from answer readiness. Sparse is evaluated on the authorized partial corpus
  (two IPCC PDFs plus demo fixtures). The full official corpus is NOT EVALUABLE: 4 of 6 PDFs are awaiting the owner.
- **No external LLM, no paid API, no hosting change.**
