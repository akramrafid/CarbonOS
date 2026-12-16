# 05 — Evaluation Protocol and Frozen Splits (Gate D)

## 1. Pre-Registered Protocol (Frozen Prior to Held-Out Testing)

All evaluation logic is implemented in `inference/esg_rag/doc_eval_harness.py` (`HARNESS_VERSION = "1.0.0"`) and verified by `tests/test_esg_doc_intelligence_eval.py`.

### Split Discipline
- **Validation (`val`, `n=24` docs, `211` present fields, `5` negative fields):** Used exclusively for error analysis, ablation comparison (`baseline_profile_v1` vs `candidate_a_token_norm_v1` vs `candidate_b_layout_guarded_v1`), and one targeted localization refinement (including the consumed unit token in value bounding boxes).
- **Held-Out Test (`test`, `n=24` docs, `210` present fields, `6` negative fields):** Disjoint template families (`val_test_family_overlap = []`), including unseen gas bills and an `UNKNOWN_PROFILE` utility bill. Executed **once after freezing all adapters and default selection**; **zero retuning** occurred after inspecting `test` results.
- **Repository Fixtures (`repo_fixtures`, `n=4` docs, `25` present fields):** Regression parity slice ensuring 100% backward compatibility with existing YAML bill cases (`base_synthetic_grid`, `d1_new_utility_and_parameter`).

---

## 2. Exact Metric Definitions, Tolerances & Denominators

1. **Field-Level Exact Match & Numeric Match:**
   - Exact match after canonical normalization (ISO `YYYY-MM-DD` dates, case-folded IDs, canonical `Decimal` numbers).
   - Numeric match tolerances (`NUMERIC_TOLERANCES`): `<= 1e-6` relative for `energy.kwh.total`, `energy.kwh.register`, `gas.volume.corrected`, `gas.volume.measured`, `cost.total`, `meter.read.*`; `<= 1e-4` relative for `demand.kw.max`, `demand.kva.max`, `meter.multiplier`, `gas.volume.correction_factor`.
2. **Presence Precision, Recall, F1 & Explicit False-Positive Rate (`FPR_neg`):**
   - On ground-truth **present** fields (`N_present`):
     - Correct `state="extracted"` value & compatible canonical unit → **`TP`**
     - Emitted `state="extracted"` with wrong value/unit → **`FP_wrong_value`** (counts in both `FP` and `FN`)
     - Omitted or non-extracted → **`FN`**
   - On ground-truth **negative / non-extractable** fields (`N_negative`: `missing`, `invalid`, `ambiguous`, `abstained`):
     - Emitted `state="extracted"` (hallucinated value!) → **`FP_hallucinated`**
     - Properly abstained / flagged / omitted → **`TN`**
   - **`Precision`** = `TP / (TP + FP_wrong_value + FP_hallucinated)`
   - **`Recall`** = `TP / (TP + FN)`
   - **`Field F1`** = `2 * P * R / (P + R)`
   - **`FPR_neg`** = `FP_hallucinated / (FP_hallucinated + TN)` (explicit denominator = `N_negative`)
3. **Abstention Coverage & Selective Risk:**
   - **`Coverage`** = `n_emitted_extracted / (N_present + N_negative)`
   - **`Selective Risk`** = `(FP_wrong_value + FP_hallucinated) / n_emitted_extracted` (fraction of emitted values that are wrong — lower is better; denominator = `n_emitted_extracted`).
4. **Document-Level Critical-Field All-Correct Rate (`DocCrit`):**
   - Fraction of documents where **every** `is_critical=True` field (`account.number`, `period.start`, `period.end`, `energy.kwh.total` or `gas.volume.corrected`) is resolved correctly (exact match if `present`, or exact non-extracted state if `invalid`/`ambiguous`/`abstained`).
5. **Source Localization (IoU):**
   - Computed **only** on fields with annotated ground-truth `expected_bbox` where the adapter emitted a matching page & `bbox`: `mean_iou` and `iou_at_0_5` (`IoU >= 0.50`), reporting exact `annotated_boxes_evaluated`.
6. **End-to-End Deterministic Accounting Consistency:**
   - Feeds extracted vs expected consumption (`kWh` or `m3`) directly into `inference/esg_rag/accounting.py:calculate()` using clearly labeled synthetic fixture factors (`SYNTH-FIXTURE-FACTOR-ELEC` = `0.580000 kgCO2e/kWh`, `SYNTH-FIXTURE-FACTOR-GAS` = `1.950000 kgCO2e/m3`), verifying `|tCO2e_pred - tCO2e_exp| <= 1e-6` on clean docs and verifying negative/invalid/ambiguous docs are blocked from emitting consumption values.
7. **Human Correction Burden:** Mean field edits required per document (`FN + FP_hallucinated`) to reach 100% ground-truth accuracy.
8. **Paired Bootstrap Intervals (`B = 1000`, `seed = 42`):** Resampled **by document** (never by independent field rows) to construct 95% confidence intervals for candidate minus baseline deltas on `field_f1`, `doc_critical_all_correct`, `selective_risk`, and `human_edits_per_doc`.

---

## 3. Pre-Registered Promotion Rules (All 7 Required for Default Promotion)

| Rule ID | Criterion |
| --- | --- |
| `meaningful_quality_gain` | (`dF1 >= +0.05` with 95% CI lower `> 0`) OR (`dDocCrit >= +0.10` with 95% CI lower `> 0`), AND `dDocCrit >= 0` |
| `zero_missing_or_negative_hallucination` | `FPR_neg == 0.0` AND `FPR_neg <= baseline` |
| `selective_risk_non_increase` | `selective_risk <= baseline` |
| `localization_preserved` | `mean_iou >= baseline - 0.02` AND `iou_at_0_5 >= 0.90` |
| `no_language_subgroup_regression` | For every language slice (`en`, `bn`, `mixed`), `candidate F1 >= baseline F1 - 0.01` |
| `zero_malformed_and_injection_breaches` | `malformed_outputs == 0` AND `injection_breaches == 0` |
| `latency_budget_ok` | `latency_p95_ms <= 50.0 ms` on CPU |

---

## 4. Reproducible Commands

```powershell
# Validation split (used for selection)
$env:PYTHONPATH="inference"
python -m esg_rag.doc_eval_harness --split val --methods baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1 --ocr-smoke --out docs/carbonos-v3/phase-04a/artifacts/eval_doc_val.json

# Held-out test split (frozen single run)
python -m esg_rag.doc_eval_harness --split test --methods baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1 --ocr-smoke --out docs/carbonos-v3/phase-04a/artifacts/eval_doc_test.json

# Authorized repo YAML fixtures parity slice
python -m esg_rag.doc_eval_harness --split repo_fixtures --methods baseline_profile_v1,candidate_a_token_norm_v1,candidate_b_layout_guarded_v1 --out docs/carbonos-v3/phase-04a/artifacts/eval_doc_repo_fixtures.json
```
