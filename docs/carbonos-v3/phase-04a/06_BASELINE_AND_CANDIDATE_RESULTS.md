# 06 — Baseline and Candidate Results (Gate E)

> **Scope & Honesty Notice:** All results below were measured strictly offline on CPU (`\$0.00 / doc`) using the frozen synthetic challenge benchmark (`carbonos-doc-intel-synth-bd-v1`, manifest SHA-256 `17e55b0392962d9f03cf03b4d70ad5da268ab724e9d3c9101bfb15f37cb49f9a`) and existing repository YAML fixtures. Because `real_consented_samples_count = 0`, **real-world production utility-bill accuracy remains `NOT_EVALUABLE`** and MUST NOT be inferred from these synthetic figures.

Raw machine-readable artifacts:
- `docs/carbonos-v3/phase-04a/artifacts/eval_doc_val.json`
- `docs/carbonos-v3/phase-04a/artifacts/eval_doc_test.json`
- `docs/carbonos-v3/phase-04a/artifacts/eval_doc_repo_fixtures.json`

---

## 1. Validation Split Results (`--split val`, `n=24` docs, `211` present fields, `5` negative fields)

| Method | Precision | Recall | Field F1 | `FPR_neg` (`n=5`) | `DocCrit` (`n=24`) | Selective Risk | Edits/Doc | Mean IoU (`IoU>=0.5`) | Acct Match (`n=21`) | Neg Blocked (`n=3`) | p95 Latency | Promoted? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline_profile_v1` | `0.9662` (`143/148`) | `0.6777` (`143/211`) | `0.7967` | `0.6000` (`3/5`) | `0.2917` (`7/24`) | `0.0338` (`5/148`) | `2.958` | `0.8848` (`0.9231`, `n=143`) | `0.5238` (`11/21`) | `1/3` | `4.251 ms` | Baseline |
| `candidate_a_token_norm_v1` | `0.9602` (`193/201`) | `0.9147` (`193/211`) | `0.9369` | **`1.0000` (`5/5`)** | `0.6667` (`16/24`) | **`0.0398` (`8/201`)** | `0.958` | **`0.8364` (`0.8860`, `n=193`)** | `0.9524` (`20/21`) | `0/3` | `6.446 ms` | **NO (REJECTED)** |
| `candidate_b_layout_guarded_v1` (initial val run, before unit-bbox union) | `1.0000` (`211/211`) | `1.0000` (`211/211`) | `1.0000` | `0.0000` (`0/5`) | `1.0000` (`24/24`) | `0.0000` (`0/211`) | `0.000` | `0.8338` (`0.8863`, `n=211`) | `1.0000` (`21/21`) | `3/3` | `8.084 ms` | **NO (failed localization gate)** |
| **`candidate_b_layout_guarded_v1` (frozen after val unit-bbox fix)** | **`1.0000` (`211/211`)** | **`1.0000` (`211/211`)** | **`1.0000`** | **`0.0000` (`0/5`)** | **`1.0000` (`24/24`)** | **`0.0000` (`0/211`)** | **`0.000`** | **`0.9522` (`0.9573`, `n=211`)** | **`1.0000` (`21/21`)** | **`3/3`** | **`7.888 ms`** | **YES (7/7 rules)** |

### Paired Bootstrap by Document on Validation (`B=1000`, `seed=42`, Candidate − Baseline)
- **`candidate_a_token_norm_v1` vs `baseline_profile_v1`:**
  - `dF1`: `+0.1402` (95% CI `[+0.0786, +0.2141]`)
  - `dDocCrit`: `+0.3750` (95% CI `[+0.2083, +0.5834]`)
  - `dSelectiveRisk`: **`+0.0060`** (95% CI `[-0.0051, +0.0191]` — **worse risk; rejected!**)
  - `dEdits/Doc`: `-2.000` (95% CI `[-2.792, -1.208]`)
- **`candidate_b_layout_guarded_v1` vs `baseline_profile_v1`:**
  - `dF1`: **`+0.2033`** (95% CI `[+0.1221, +0.3049]`)
  - `dDocCrit`: **`+0.7083`** (95% CI `[+0.5417, +0.8750]`)
  - `dSelectiveRisk`: **`-0.0338`** (95% CI `[-0.0625, -0.0117]`)
  - `dEdits/Doc`: **`-2.958`** (95% CI `[-4.083, -1.917]`)

---

## 2. Held-Out Test Split Results (`--split test`, FROZEN SINGLE RUN, `n=24` docs, `210` present fields, `6` negative fields)

Zero code or threshold edits occurred after observing held-out `test` results. Held-out `test` spans 4 disjoint template families, including industrial gas bills (`m3`/`ঘনমিটার`) and an `UNKNOWN_PROFILE` unconfigured utility bill:

| Method | Precision | Recall | Field F1 | `FPR_neg` (`n=6`) | `DocCrit` (`n=24`) | Selective Risk | Edits/Doc | Mean IoU (`IoU>=0.5`) | Acct Match (`n=21`) | Neg Blocked (`n=3`) | p95 Latency | Promoted? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `baseline_profile_v1` | `0.9672` (`118/122`) | `0.5619` (`118/210`) | `0.7108` | `0.5000` (`3/6`) | `0.0833` (`2/24`) | `0.0328` (`4/122`) | `3.958` | `0.9229` (`0.9661`, `n=118`) | `0.2857` (`6/21`) | `1/3` | `4.579 ms` | Baseline |
| `candidate_a_token_norm_v1` | `0.9632` (`183/190`) | `0.8714` (`183/210`) | `0.9150` | **`1.0000` (`6/6`)** | `0.6250` (`15/24`) | **`0.0368` (`7/190`)** | `1.375` | **`0.8450` (`0.8962`, `n=183`)** | `0.9524` (`20/21`) | `0/3` | `6.352 ms` | **NO (REJECTED)** |
| **`candidate_b_layout_guarded_v1`** | **`1.0000` (`210/210`)** | **`1.0000` (`210/210`)** | **`1.0000`** | **`0.0000` (`0/6`)** | **`1.0000` (`24/24`)** | **`0.0000` (`0/210`)** | **`0.000`** | **`0.9441` (`0.9524`, `n=210`)** | **`1.0000` (`21/21`)** | **`3/3`** | **`8.257 ms`** | **YES (7/7 rules)** |

### Paired Bootstrap by Document on Held-Out Test (`B=1000`, `seed=42`)
- **`candidate_a_token_norm_v1` vs `baseline_profile_v1`:**
  - `dF1`: `+0.2042` (95% CI `[+0.1369, +0.2783]`)
  - `dDocCrit`: `+0.5417` (95% CI `[+0.3333, +0.7500]`)
  - `dSelectiveRisk`: **`+0.0040`** (95% CI `[-0.0146, +0.0251]`)
  - `dEdits/Doc`: `-2.583` (95% CI `[-3.334, -1.792]`)
- **`candidate_b_layout_guarded_v1` vs `baseline_profile_v1`:**
  - `dF1`: **`+0.2892`** (95% CI `[+0.2068, +0.3891]`)
  - `dDocCrit`: **`+0.9167`** (95% CI `[+0.7917, +1.0000]`)
  - `dSelectiveRisk`: **`-0.0328`** (95% CI `[-0.0616, -0.0083]`)
  - `dEdits/Doc`: **`-3.958`** (95% CI `[-4.958, -3.042]`)

---

## 3. Repository Fixtures Parity Slice (`--split repo_fixtures`, `n=4` docs, `25` present fields)

All three adapters achieved exact **`1.0000` F1 (`25/25` TP, `0` FP, `0` FN, `3/3` accounting exact match)** on `tests/fixtures/bill_cases/` (`base_synthetic_grid` + `d1_new_utility_and_parameter` including both register tables and the Bengali utility profile), proving **zero regression** on legacy YAML bill cases.

---

## 4. Stratified Held-Out Test Breakdown (Small Groups Kept Explicitly Visible)

| Stratification Axis | Slice (`n_docs`) | Baseline F1 (`DocCrit`) | Candidate A F1 (`DocCrit`) | Candidate B F1 (`DocCrit`) |
| --- | --- | --- | --- | --- |
| **Language** | `en` (`n=15`) | `0.6700` (`0.0667`) | `0.9120` (`0.6667`) | `1.0000` (`1.0000`) |
| **Language** | `bn` (`n=8`) | `0.7719` (`0.1250`) | `0.9091` (`0.5000`) | `1.0000` (`1.0000`) |
| **Language** | `mixed` (`n=1` — small group) | `0.8000` (`0.0000`) | `1.0000` (`1.0000`) | `1.0000` (`1.0000`) |
| **Template Family** | `test_en_multicolumn_grid` (`n=6`) | `0.7586` (`0.0000`) | `1.0000` (`1.0000`) | `1.0000` (`1.0000`) |
| **Template Family** | `test_bn_gas_and_grid` (`n=6`) | `0.8222` (`0.1667`) | `0.9907` (`1.0000`) | `1.0000` (`1.0000`) |
| **Template Family** | `test_ocr_degraded_skew` (`n=6`) | `0.3881` (`0.0000`) | `0.8043` (`0.1667`) | `1.0000` (`1.0000`) |
| **Template Family** | `test_edge_missing_ambiguous` (`n=6`) | `0.7955` (`0.1667`) | `0.8387` (`0.3333`) | `1.0000` (`1.0000`) |
| **Scan Quality** | `digital_clean` (`n=12`) | `0.8495` (`0.1667`) | `0.9811` (`0.8333`) | `1.0000` (`1.0000`) |
| **Scan Quality** | `ocr_clean` (`n=4`) | `0.7500` (`0.0000`) | `0.9859` (`1.0000`) | `1.0000` (`1.0000`) |
| **Scan Quality** | `ocr_degraded` (`n=8`) | `0.4000` (`0.0000`) | `0.7521` (`0.1250`) | `1.0000` (`1.0000`) |

---

## 5. Selected Default & Justification

**Selected Default (`DEFAULT_METHOD`):** `candidate_b_layout_guarded_v1` — promoted strictly after passing all **7/7 pre-registered promotion rules** on `val`, confirmed with zero retuning on disjoint held-out `test` (7/7 rules passed) and 100% parity on `repo_fixtures`. `baseline_profile_v1` remains selectable via `?method=baseline_profile_v1` for reproducible regression comparison, while `candidate_a_token_norm_v1` remains explicitly non-default (`experimental`) as a documented negative control.
