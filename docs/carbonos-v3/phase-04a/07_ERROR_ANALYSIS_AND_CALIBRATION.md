# 07 — Error Analysis, Negative Findings and Calibration (Gate E)

## 1. Documented Negative Results (Preserved Honestly)

Phase 04A produced **two genuine negative results** that directly shaped the final architecture and validated that our pre-registered promotion gates carry real teeth:

### Negative Finding #1: `candidate_a_token_norm_v1` Increased False-Positive Hallucinations & Selective Risk
- **Hypothesis tested:** Splitting attached EN/BN units (`14400kWh`, `৳১,২৫,০০০/-`, `১২,৫০০কি.ও.ঘ.`), colon/equals pairs, and supporting `dd-Mon-yyyy` / `Mon dd, yyyy` dates alone would be sufficient to improve extraction quality safely.
- **Measured outcome (NEGATIVE — REJECTED):**
  - On `val`: `FPR_neg` **degraded from `0.6000` (`3/5`) to `1.0000` (`5/5`)**, and `selective_risk` **degraded from `0.0338` to `0.0398`** (`+0.0060`).
  - On `test`: `FPR_neg` **doubled from `0.5000` (`3/6`) to `1.0000` (`6/6`)**, and `selective_risk` **degraded from `0.0328` to `0.0368`** (`+0.0040`).
- **Root cause:** In 2-column rows where `Max Demand` is blank (`Max Demand    Amount Payable ৳1,25,000/-`), the baseline failed to parse `৳1,25,000/-` and accidentally avoided hallucinating it on attached-currency bills. Once Candidate A cleanly normalized `৳1,25,000/- → 125000 BDT` **without** cross-column anchor stop boundaries, it scanned past `Amount Payable` and hallucinated `125000` into `demand.kw.max` on **every** missing-demand row — and similarly extracted low-OCR-confidence values without abstaining!
- **Engineering lesson:** Higher recall without layout boundaries, unit-dimension checks, conflict checks, and abstention makes climate-accounting extraction **more dangerous**, not safer.

### Negative Finding #2: Initial `candidate_b_layout_guarded_v1` Validation Run Failed the Localization Gate
- **Measured outcome on first `val` run:** Despite `F1 = 1.0000` and `FPR_neg = 0.0000`, `candidate_b` scored `mean_iou = 0.8338` (`iou_at_0_5 = 0.8863`) vs baseline `0.8848` (`0.9231`) — **automatically rejected (`PROMOTED = False`)** by the pre-registered `localization_preserved` gate!
- **Root cause:** After splitting attached value+unit cells (`14,400kWh` → `14,400` + `kWh`), `_take_candidate()` returned only the numeric sub-word's bounding box `[w]`, discarding the adjacent unit word's bounding box.
- **Targeted validation-only fix:** Returning `[w, unit_word]` whenever an adjacent unit token is consumed highlights **both the figure and its printed unit** for the Evidence Vault reviewer and raised `mean_iou` on `val` from `0.8338 → 0.9522` (`iou_at_0_5 = 0.9573`, `+0.0674` above baseline) — generalizing cleanly to held-out `test` (`mean_iou = 0.9441`, `iou_at_0_5 = 0.9524`).

---

## 2. Error Taxonomy by Failure Category & Language

### Baseline (`baseline_profile_v1`) Failure Breakdown
- **Validation (`val`, `71` total field failures across `24` docs):**
  - `MISSED_PRESENT`: `66` — caused by (a) y-jitter > `0.5 * height` splitting OCR rows (`val_skewed_noisy_ocr` collapsed to `F1 = 0.3333`, `7.0` edits/doc), (b) attached units (`14400kWh`, `৳১,২৫,০০০/-`, `১২,৫০০কি.ও.ঘ.`), (c) unrecognized Bangla unit tokens (`কি.ও.ঘ.`, `টাকা`, `কি.ও.`), (d) date formats `01-May-2026` / `May 1, 2026` / `০১-মে-২০২৬`, and (e) colon/equals tokens (`Account No:SYN-*`, `MF=40`).
  - `WRONG_VALUE`: `2` — silent unit drop on Bangla/MWh tokens where unit was unrecognized and defaulted to `kWh` without scaling.
  - `HALLUCINATED_ON_MISSING`: `1` — cross-column scan copied `Amount Payable` into blank `Max Demand`.
  - `HALLUCINATED_ON_INVALID`: `1` — `Total Energy 14400 BDT` coerced `14400` as `kWh` despite explicit `BDT` currency unit.
  - `HALLUCINATED_ON_AMBIGUOUS`: `1` — took the first of two conflicting `Total Energy` rows without alerting the reviewer.
- **Held-Out Test (`test`, `95` total field failures across `24` docs):**
  - `MISSED_PRESENT`: `91` (including `100%` miss on the `UNKNOWN_PROFILE` doc, `test_ocr_degraded_skew` `F1 = 0.3881`, `test_en_multicolumn_grid` `DocCrit = 0.0000`), `WRONG_VALUE`: `1`, `HALLUCINATED_ON_MISSING`: `1`, `HALLUCINATED_ON_AMBIGUOUS`: `1`, `HALLUCINATED_ON_INVALID`: `1`.
  - **Language disparity in baseline:** On `val`, Bangla (`F1 = 0.7586`, `3.3` edits/doc) and mixed (`F1 = 0.7586`, `3.5` edits/doc) lagged English (`F1 = 0.8324`, `2.58` edits/doc) due to Bangla unit tokens and date formats. On `test`, English dropped even lower (`F1 = 0.6700`) because `test` placed heavy attached-unit + `Mon dd, yyyy` + `UNKNOWN_PROFILE` cases in English.

### Candidate B (`candidate_b_layout_guarded_v1`) Residual Risks & Limitations
- On the controlled synthetic benchmark (`val` + `test` + `repo_fixtures`), Candidate B recorded `0` field errors across all `EN`, `BN`, and `mixed` slices, `100%` detection of missing (`3/3` test), invalid unit (`1/1`), ambiguous conflict (`1/1`), and low-OCR abstention (`1/1`).
- **Critical scientific caveat (WHY `1.0000` synthetic ≠ `1.0000` real-world):** Real scanned Bangladesh utility bills exhibit failure modes **not present** in the synthetic word-layout benchmark:
  1. Tesseract `ben+eng` character confusions on Bengali conjuncts (যুক্তবর্ণ), dot-matrix thermal fading, rubber stamps overlapping totals, and skewed multi-level tariff tables.
  2. Arbitrary issuer phrasing outside seed/fallback anchors (requiring profile onboarding via `bill_profiles` YAML).
  3. Complex vertical multi-row meter-register grids where column alignment uses x-coordinates rather than reading order.

---

## 3. Calibration & Probability Policy

- **Why ECE / Brier Score is `NOT_APPLICABLE` in Phase 04A:** Deterministic rule matches do **not** produce statistical probabilities; therefore CarbonOS emits `model_confidence = None` (`—` in Evidence Vault) instead of fabricating pseudo-probabilities.
- **Measured OCR Confidence Abstention:** Only real Tesseract word confidences (`0.0–1.0` when `source == "ocr"`) populate `model_confidence`. Values below per-field thresholds (`0.85` for consumption/cost, `0.80` for account/meter/period, `0.75` default) abstain (`state="abstained"`, `value=None`, `abstain_reason="LOW_OCR_CONFIDENCE:..."`). Empirical calibration curves (ECE / Brier / reliability diagrams) over real Tesseract `ben+eng` outputs will be computed once consented real scanned utility bills (`n >= 50` annotated scanned pages) become available.
- **Local OCR Smoke Status:** On the Windows development workstation (`tesseract` binary not installed locally), `--ocr-smoke` honestly reported `OCR_UNAVAILABLE`. On Ubuntu CI (`esg-ci` with `tesseract-ocr` + `tesseract-ocr-ben` installed), live rendered PNG OCR smoke executes with CER/WER measurement.
