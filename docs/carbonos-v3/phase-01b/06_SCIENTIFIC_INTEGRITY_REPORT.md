# 06 — Scientific Integrity & Deterministic Accounting Report

**Commits:** `0ea908d` (`fix(science): remove fabricated fire alerts and constrain synthetic baselines`), `726ba50`

---

## 1. Elimination of Fabricated Scientific Behavior

### Removed: `random_trigger_fire_alert` (`inference/carbon_monitoring/router.py`)
- **Finding:** Production analysis job execution contained `elif random_trigger_fire_alert(coords):`, which seeded `random` on latitude and had a 20% probability of writing a fabricated `"fire_risk"` `CarbonAlert` claiming *"High canopy dryness and elevated thermal readings suggest fire risk"* without any thermal sensor or NASA FIRMS observation.
- **Remediation (`0ea908d`):**
  - Completely removed `random_trigger_fire_alert` from `inference/carbon_monitoring/router.py`.
  - Replaced with deterministic `evaluate_fire_risk_signal(thermal_anomaly_kelvin=None, firms_hotspot_count=0)`, which returns `False` by default and triggers **only** when verifiable external thermal input (`>= 315.0 K`) or active FIRMS hotspot detections (`> 0`) are supplied.
- **Regression Proof:** `tests/test_scientific_integrity.py::test_random_fire_alert_generator_removed_from_production_router` (**PASS**).

### Constrained: Synthetic Control Baselines (`inference/carbon_monitoring/baseline.py`)
- **Finding:** When real EO donor rasters are unavailable, `SyntheticControlEngine.generate_candidate_donors()` generates synthetic trajectories using `np.random.normal` / `np.random.uniform`.
- **Remediation (`0ea908d`):**
  - Attached full 5-dimension `provenance` (`origin="synthetic"`, `verification="not_verifiable"`, `can_display_live_badge=False`, `vvb_eligible=False`) and explicit `experimental_disclaimer: "EXPERIMENTAL SYNTHETIC BASELINE — simulated donor trajectories (NOT assurance-grade or VVB-eligible)."` to `run_dynamic_baseline_assessment()` outputs whenever `baseline_data_origin != "real_eo_donor_trajectories"`.
  - Enforced `vvb_baseline_eligible = False` for all simulated donor baselines.
- **Regression Proof:** `tests/test_scientific_integrity.py::test_synthetic_baseline_carries_non_assurance_provenance_and_blocks_vvb` (**PASS**).

### Verified: Synthetic Biomass Model VVB Blocking (`inference/models/carbon_model_meta.json` & `report_generator.py`)
- Confirmed `carbon_model_meta.json` explicitly declares `"trained_on": "synthetic-v1"` and `"vvb_eligible": false`.
- Confirmed `inference/carbon_monitoring/report_generator.py:583` appends blocker `"MODEL_TRAINED_ON_SYNTHETIC_DATA"` whenever `model_trained_on` begins with `"synthetic"`, preventing assurance-grade VVB dossier sign-off on synthetic models.

---

## 2. Preservation of Deterministic Decimal GHG Accounting

- Zero LLM calls exist on any Scope 1, Scope 2, or Scope 3 calculation path.
- `inference/esg_rag/accounting.py` preserves arbitrary-precision `Decimal` arithmetic, strict unit normalization (`pint` / `parameters.yaml`), separate Scope 2 location-based vs market-based reporting (refusing combined-margin factors for Scope 2 location-based), GWP basis consistency (`AR5` vs `AR6`), and dual-control review/lock enforcement.
- Verified end-to-end exact calculation determinism (`14,400.00 kWh × 0.663096 kgCO2e/kWh = 9.54858240 tCO2e`, delta `0.00000000`, exact match `<= 1e-6`) in both `tests/test_esg_accounting.py` and `esg_rag.eval`.
