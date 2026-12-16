# 11 — Latency, Cost, Resource Usage and Gate H Performance Report

## 1. Document Intelligence CPU Latency, Memory, Throughput & Cost

Measured offline on local CPU (`Windows-11`, AMD64 16 logical cores, Python `3.13.1`, zero GPU, zero external API calls, `\$0.00 / doc`) from frozen artifacts `eval_doc_val.json`, `eval_doc_test.json`, and `eval_doc_repo_fixtures.json`:

| Split (`n_docs`) | Method | Latency p50 | Latency p95 | Peak Traced Heap (`tracemalloc`) | Throughput | External API Calls | Cost / Doc |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `val` (`n=24`) | `baseline_profile_v1` | `3.603 ms` | `4.251 ms` | `149.41 KiB` | `223.94 docs/s` | `0` | `\$0.00` |
| `val` (`n=24`) | `candidate_a_token_norm_v1` | `5.322 ms` | `6.446 ms` | `212.22 KiB` | `158.47 docs/s` | `0` | `\$0.00` |
| `val` (`n=24`) | **`candidate_b_layout_guarded_v1`** | **`6.998 ms`** | **`7.888 ms`** | **`265.01 KiB`** | **`124.58 docs/s`** | **`0`** | **`\$0.00`** |
| `test` (`n=24`) | `baseline_profile_v1` | `3.855 ms` | `4.579 ms` | `149.90 KiB` | `226.66 docs/s` | `0` | `\$0.00` |
| `test` (`n=24`) | `candidate_a_token_norm_v1` | `5.368 ms` | `6.352 ms` | `208.35 KiB` | `159.79 docs/s` | `0` | `\$0.00` |
| `test` (`n=24`) | **`candidate_b_layout_guarded_v1`** | **`7.219 ms`** | **`8.257 ms`** | **`556.32 KiB`** | **`79.05 docs/s`** | **`0`** | **`\$0.00`** |
| `repo_fixtures` (`n=4`) | **`candidate_b_layout_guarded_v1`** | **`9.781 ms`** | **`9.902 ms`** | **`182.60 KiB`** | **`108.20 docs/s`** | **`0`** | **`\$0.00`** |

- **Model weight footprint:** `0 bytes` (pure deterministic Python + existing `pint`/`PyYAML`/`pydantic` stack).
- **Render 512 MB safety:** Lazy `_safe_check_tesseract()` ensures `esg_app` imports cleanly on lightweight `requirements-esg.txt` containers without `cv2`, `torch`, or heavyweight OCR/ML libraries.
- **Linux CI (`esg-ci` `backend` job `153406191921`) runtime:** `candidate_b_layout_guarded_v1` API suggestion requests logged `1.67 ms` and `2.06 ms` server-side latency per bill; full `val` benchmark + live Ubuntu Tesseract OCR smoke completed in `~1.7 s`.

---

## 2. Gate H Performance & Bundle Protection (CI Lab Evidence — Exact Code SHA `f85eace9e412e6afa2240e9f544c9922c5b84536`)

### Architectural Guards Applied in Phase 04A
- `EvidenceVault.jsx` lazily imports `DocumentReview` via `next/dynamic(..., { ssr: false })`.
- `DocumentReview.jsx` lazily imports `ExtractionSuggestionsPanel` via `next/dynamic(..., { ssr: false })`.
- Verified by `tests/js/evidenceSuggestions.test.mjs` — adds **0 KB** to initial `/platform/esg`, `/`, `/carbon-monitoring`, and `/platform/marketplace` bundles, and reduced initial `/platform/esg?section=evidence` mobile LCP from `4269 ms` (pre-lazy local check) to **`3929 ms`** in CI (`-340 ms`).

### Remote CI Lighthouse Lab Results (`phase03-qa` Run `49793306561`, Job `153406370232`, 3 Runs / Route / Profile = 36 Runs, `0` Errors)

> **Lab vs Field Separation:** All values below are **synthetic Lighthouse lab measurements** (`ubuntu-24.04` headless Chromium, Moto G Power 4G throttling). Real-user field Core Web Vitals (CrUX / RUM) remain `NOT_MEASURED` pending production deployment.
> **Owner-Approved Interim ESG Mobile Guard (Phase 04A):** `Perf >= 85`, `LCP <= 4.2 s`, `CLS <= 0.1`, `TBT <= 150 ms` on `/platform/esg*` while keeping the original `>= 90 / <= 2.5 s` target unchanged and strict `>= 90 / <= 2.5 s` on `/`, `/carbon-monitoring`, `/platform/marketplace` (desktop `>= 95`).

| Profile | Route | Perf Median (Min–Max) | A11y Median | LCP Median (Min–Max) | TBT Median (Min–Max) | CLS Median | Total / Script KB | Gate H Guard | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `desktop` | `/` | `100` (`100–100`) | `100` | `418 ms` (`416–418`) | `15 ms` (`15–17`) | `0.0014` | `937 / 412 KB` | `Perf >= 95` | **PASS** |
| `desktop` | `/platform/esg` | `98` (`98–99`) | `100` | `1047 ms` (`888–1055`) | `0 ms` (`0–0`) | `0.0560` | `775 / 452 KB` | `Perf >= 95` | **PASS** |
| `desktop` | `/platform/esg?section=ledger` | `97` (`97–97`) | `100` | `1267 ms` (`1267–1269`) | `0 ms` (`0–0`) | `0.0479` | `733 / 450 KB` | `Perf >= 95` | **PASS** |
| `desktop` | `/platform/esg?section=evidence` | `97` (`97–97`) | `100` | `1285 ms` (`1271–1290`) | `0 ms` (`0–0`) | `0.0007` | `738 / 457 KB` | `Perf >= 95` | **PASS** |
| `desktop` | `/carbon-monitoring` | `98` (`98–98`) | `98` | `1177 ms` (`1171–1199`) | `0 ms` (`0–0`) | `0.0007` | `739 / 476 KB` | `Perf >= 95` | **PASS** |
| `desktop` | `/platform/marketplace` | `100` (`100–100`) | `98` | `332 ms` (`331–333`) | `0 ms` (`0–35`) | `0.0017` | `730 / 484 KB` | `Perf >= 95` | **PASS** |
| `mobile-4g` | `/` | `94` (`94–94`) | `100` | `1664 ms` (`1662–1666`) | `264 ms` (`252–268`) | `0.0005` | `863 / 348 KB` | `Perf >= 90, LCP <= 2.5s` | **PASS** |
| `mobile-4g` | `/platform/esg` | `87` (`87–87`) | `100` | `3934 ms` (`3928–3970`) | `119 ms` (`95–121`) | `0.0000` | `508 / 323 KB` | Interim `>= 85, <= 4.2s, TBT <= 150, CLS <= 0.1` | **PASS (Interim)** |
| `mobile-4g` | `/platform/esg?section=ledger` | `87` (`87–87`) | `100` | `3934 ms` (`3933–3966`) | `77 ms` (`74–79`) | `0.0000` | `466 / 322 KB` | Interim `>= 85, <= 4.2s, TBT <= 150, CLS <= 0.1` | **PASS (Interim)** |
| `mobile-4g` | `/platform/esg?section=evidence` | `87` (`85–87`) | `100` | `3929 ms` (`3927–4306`) | `75 ms` (`72–81`) | `0.0000` | `471 / 328 KB` | Interim `>= 85, <= 4.2s, TBT <= 150, CLS <= 0.1` | **PASS (Interim)** |
| `mobile-4g` | `/carbon-monitoring` | `100` (`100–100`) | `98` | `1212 ms` (`1209–1213`) | `76 ms` (`75–91`) | `0.0000` | `484 / 349 KB` | `Perf >= 90, LCP <= 2.5s` | **PASS** |
| `mobile-4g` | `/platform/marketplace` | `98` (`95–99`) | `98` | `1364 ms` (`1363–1367`) | `157 ms` (`112–258`) | `0.0121` | `453 / 315 KB` | `Perf >= 90, LCP <= 2.5s` | **PASS** |

- **Zero regression vs Phase 03-R (`c366d2a`):** All 6 desktop medians `97–100`, all 3 public/core mobile medians `94–100` (`LCP 1.21–1.66 s`), and all 3 ESG mobile medians `87` (`LCP 3.93 s`, `TBT 75–119 ms`, `CLS 0`). Long-term goal of `Perf >= 90 / LCP <= 2.5 s` on `/platform/esg*` remains documented for a future server-aware session checkpoint.
