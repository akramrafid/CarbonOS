# 07 — Scientific & Carbon-Accounting / dMRV Audit

- **Audit Date:** 2026-12-08
- **Standards Assessed (Current Authoritative Status Verified 2026-12-08):** GHG Protocol Corporate Standard / Scope 2 Guidance (2015, currently under multi-year revision debate on hourly matching & deliverability) / Scope 3 Standard, ISO 14064-1:2018, ISSB IFRS S2 (2025/2026 amendments effective Jan 1, 2027 adding jurisdictional relief & Scope 3 Cat 15 clarifications), GRI 305, EU CBAM (**Definitive Period took effect Jan 1, 2026**; certificate sales begin Feb 1, 2027; first annual surrender for 2026 emissions due Sept 30, 2027; textiles not yet in Annex I but widely projected post-2030), Verra VM0047 v1.1 (active ICVCM CCP-approved ARR methodology; v1.0→v1.1 transition deadline Dec 31, 2026). *Note: Applicability of each standard depends on jurisdiction, customer export market, and assurance scope; none is universally mandatory for all Bangladesh entities.*

---

## 1. GHG Accounting Compliance Matrix (`main` @ `0e8a59a`)

| Accounting Requirement | Status on `main` | Exact Code Evidence | Audit Assessment & Required Remediation |
|---|---|---|---|
| **GHG Protocol Scope 1** | **Implemented (Strong)** | `inference/esg_rag/accounting.py:42-62` (`diesel`, `petrol`, `lpg`, `natural_gas`, `furnace_oil`, `wood`, `solid_biomass`, `refrigerant`) | Pure `Decimal`, gas-level decomposition, biogenic CO₂ separated outside scopes, HCFCs (Montreal Protocol) separated from Scope 1 total, refrigerant mass balance with dated equipment register (`DATA_INCONSISTENT` on negative balance). |
| **GHG Protocol Scope 2 (Location & Market-Based)** | **Implemented (Strong)** | `accounting.py:420-540` (`allowed_factor_kinds`, `market_pieces`, `Instrument`) | Separates location-based & market-based totals. Enforces Scope 2 market hierarchy: (1) Contractual instruments (I-RECs/PPAs with quality criteria) → (2) Supplier-specific → (3) Residual mix → (4) Grid average fallback (explicitly flagged `MARKET_FALLBACK_GRID_AVERAGE`). Explicitly blocks CDM Tool 07 combined-margin factors (`MARGIN_FACTOR_NOT_ALLOWED`). |
| **GHG Protocol Scope 3** | **NOT IMPLEMENTED on `main`** | `inference/esg_rag/ledger.py:38, 1258-1259` (`"scope3": None, "scope3_status": "NOT_INCLUDED"`) | **Critical Gap:** Scope 3 ledger code + migration `0012` sit unmerged on `origin/integration/unify-main` (`8549ebc`), while legacy `calculation_engine.py` contains unverified hardcoded EEIO constants (`UNVERIFIED`). Meanwhile, `/` hero and `/platform/saas-dashboard` falsely claim `SCOPE 1–3` / `Scope 1–3 Assured`! |
| **Organizational Boundaries** | **Implemented** | `accounting.py:384-394` (`operational_control`, `financial_control`, `equity_share`) | Applies `0%`/`100%` for control approaches and `equity_share_pct / 100` for equity share. Dated facility ownership changes sit unmerged on `origin/integration/unify-main`. |
| **Operational Boundaries & Memo Items** | **Implemented** | `accounting.py:64-68` (`electricity_export`, `onsite_renewable_generation`, `captive_generation_output`) | Reported as memo items, never netted against gross emissions; captive generator fuel counted in Scope 1 without double-counting kWh in Scope 2. |
| **Emission Factor Provenance & Versioning** | **Implemented (Engine) / Blocked (BD Grid Data)** | `ledger_models.py:263-310`, `factors/bd_grid/sources.json` | Engine enforces `APPROVED` status, `version`, `valid_from`/`valid_to`, dual-control `created_by != approved_by`. **Data Blocker:** Bangladesh primary grid sources (`BPDB 2023-24/2024-25`, `Petrobangla GCV`, `BPC`, `Coal Operators`, `India CEA`, `IFI v2.0`, `Ember`) are ALL `NOT_LOCATED` / `AWAITING_OWNER_FILE` / `UNVERIFIED_FROM_SPEC`. |
| **Unit Conversions & Energy Basis** | **Implemented** | `accounting.py:13-30, 260-310` (`HeatingValue`, `volume_correction`) | Canonical units enforced (`UnitError` on invalid units). Natural gas supports energy basis `m³ × volume_correction × GCV × (NCV/GCV) → GJ (NCV)`, flagging `MISSING_HEATING_VALUE` or `HIGH_UNCERTAINTY` on defaults. |
| **GWPs (AR5 / AR6)** | **Implemented** | `inference/esg_rag/gwp.py`, `accounting.py:35` | Explicit `gwp_basis` enforced; mixed GWP bases across factors within a single calculation run raise a blocking exception. |
| **Reporting Periods & Base-Year Recalculation** | **Partial (Base-year policy missing on `main`)** | `ledger.py` (`OPEN` → `LOCKED` → `RESTATED` snapshots); base-year policy sits unmerged on `origin/integration/unify-main` | Supports period locking, immutable `ReportSnapshot`, and restatements. Formal base-year recalculation threshold & structural-change policy must be merged from `integration/unify-main` and wired into UI. |
| **Uncertainty Quantification** | **Implemented** | `accounting.py:30-31, 397-401` | Propagates activity & factor uncertainties via IPCC 2006 Vol. 1 Ch. 3 Approach 1 (Eq. 3.1 products, Eq. 3.2 sums). |
| **Gross Emissions vs Removals / Offsets / Avoided Emissions** | **Partial** | `accounting.py` (gross Scope 1–2 only; no netting), `SaaSDashboard.jsx` | Core `accounting.py` correctly prevents netting memo/offset items against gross Scope 1–2. **UI Defect:** `SaaSDashboard.jsx` blurs `"Emissions Abated & Inset: 1,850 tCO2e"` without clean GHG Protocol separation of gross emissions vs removals vs retired offsets vs avoided emissions. |
| **Carbon Credit Issuance, Retirement & Double Counting** | **Modelled Locally Only / No External Registry Auth** | `backend/national_registry_bridge/models.py` (`polygon_geojson` overlap guard, `CorrespondingAdjustment`, `article62_loa_status`) | Good schema design (explicit Corresponding Adjustment tracking, AOI overlap check, LoA status), but operates purely in local DB / sandbox mock mode — zero live Verra, Gold Standard, CAD Trust, or DoE API authorization. |
| **Methodology-Specific dMRV (Verra VM0047 / IPCC Tier 3)** | **Structurally Sound Code / Scientifically Invalid Models & Baselines** | `inference/carbon_monitoring/{estimator,baseline,uncertainty,provenance}.py` | Multi-pool formulas (`AGB + BGB + SOC`), Verra precision deduction (`15%` RME threshold at 90% CI), and SHA-256/Ed25519 provenance chains are coded cleanly. **Critical Scientific Defects:** (1) ML models trained on `synthetic-v1` (`vvb_eligible: false`), (2) `SyntheticControlEngine.generate_candidate_donors` (`baseline.py:21-90`) fabricates donor & project time-series using `np.random.normal()`, (3) `router.py:285` triggers 20% random fire alerts (`random_trigger_fire_alert`). |
| **EU CBAM Export** | **Implemented (Transitional Schema)** | `inference/esg_rag/regulatory_exports.py` (`eu-cbam-transitional-2023-1773-v1`) | Deterministic direct + indirect SEE (`tCO2e/t`) XML & JSON export, blocking on missing factors. Needs update from transitional 2023/1773 schema to definitive-period (2026–2027) verification & precursor fields. |

---

## 2. End-to-End Calculation Traces (3 Representative Paths)

### Trace 1: Scope 1 Natural Gas Stationary Combustion (Energy Basis)
- **Entrypoint:** `POST /api/esg/periods/{period_id}/calculate` → `inference/esg_rag/ledger.py` → `inference/esg_rag/accounting.py`
- **Inputs:** `Activity(activity_type="natural_gas", quantity=Decimal("10000"), unit="m3", volume_correction=Decimal("1.0"), heating_value=HeatingValue(gcv_mj_per_m3=Decimal("38.5"), ncv_to_gcv=Decimal("0.90"), ...))` + approved `Factor(unit="GJ", gases=[CO2, CH4, N2O])` + `Facility(operational_control=True)`.
- **Formula:**
  1. `inclusion_share = Decimal("1")` (`accounting.py:385`).
  2. Energy conversion: `GJ_NCV = (m3 × volume_correction × gcv_mj_per_m3 × ncv_to_gcv) / 1000` = `(10000 × 1.0 × 38.5 × 0.90) / 1000 = 346.5 GJ`.
  3. Gas-level emissions: `emissions_kg = Σ (GJ_NCV × gas_kg_per_gj × GWP[gwp_basis][gas])` in exact `Decimal`.
  4. Uncertainty: IPCC Approach 1 quadrature (`sqrt(U_activity^2 + U_hv^2 + U_factor^2)`).
- **Output & Provenance:** Emits immutable `CalculationLine` recording `factor_id`, `factor_version`, `formula` string, `data_quality`, and `uncertainty_pct`. If `heating_value` is missing → blocking `MISSING_HEATING_VALUE`. If `is_default=True` → `HIGH_UNCERTAINTY` flag. **Verdict: Scientifically sound.**

### Trace 2: Scope 2 Grid Electricity (Location-Based + Market-Based Hierarchy)
- **Entrypoint:** `POST /api/esg/bills/{bill_id}/post` → `POST /api/esg/periods/{period_id}/calculate` → `accounting.py:420-540`
- **Inputs:** `Activity(activity_type="electricity", quantity=Decimal("14400"), unit="kWh", period_start=2025-06-15, period_end=2025-07-15)` (spans Bangladesh July 1 fiscal year boundary!), optional `Instrument(instrument_type="I-REC", mwh=Decimal("5"), kg_per_kwh=Decimal("0"))`.
- **Formula:**
  1. **Fiscal-year pro-rata split (`month_segments`, `accounting.py:466-481`):** Splits multi-month bill by calendar days into June & July segments, assigning exact remainder to final segment so sum equals `14,400 kWh`.
  2. **Location-based:** `select_factor(..., method="location")` requires `factor.kind == "grid_average"` and `factor.region == facility.grid_region`. Rejects any CDM `grid_combined_margin` (`MARGIN_FACTOR_NOT_ALLOWED`). If no approved BD grid factor exists → `MISSING_FACTOR` (blocking).
  3. **Market-based (`market_pieces`):** Applies approved `5,000 kWh` I-REC at `0 kg/kWh`, then falls through hierarchy (`supplier_specific` → `residual_mix` → `grid_average` flagged `MARKET_FALLBACK_GRID_AVERAGE`) for remaining `9,400 kWh`.
- **Known Failing Gate in Repo (`tests/eval_results.json`):** `emission_determinism` FAILED (`expected_tons: 9.54858240` vs `calculated_tons: 0.0`, flag `PROVISIONAL_FACTOR`) because the evaluation harness tested an unapproved/provisional factor (`0.663096`) which the strict engine refused to treat as deterministic inventory output (`0.0`). **Verdict: Engine logic is rigorous; evaluation harness & official BD grid factor sourcing need alignment.**

### Trace 3: dMRV Multi-Pool Forest Carbon Stock & Verra Precision Deduction
- **Entrypoint:** `POST /api/carbon/analyze` → `inference/carbon_monitoring/router.py` → `estimator.py:66-101` → `uncertainty.py`
- **Inputs:** GeoJSON polygon in Sundarbans (`lat=22.1, lng=89.5`) → `determine_stratum()` = `"SUNDARBANS_MANGROVE"`.
- **Formula (`calculate_multi_pool`, `estimator.py:66-101`):**
  1. `carbon_agb` predicted by `carbon_rf_model.joblib` / `carbon_xgb_model.joblib` (**trained on `synthetic-v1`**).
  2. `carbon_bgb = carbon_agb × 0.49` (`root_shoot_ratio`, Mahmood et al. 2019 / IPCC Wetlands).
  3. `soc_pct = 2.4 + (max(0, ndvi) × 0.6)` → `carbon_soc = 0.82 (g/cm³) × 100 (cm) × soc_pct`. *(Wait — unit check alert!! `bulk_density (g/cm³) × depth (cm) × soc_pct (%)` = `0.82 × 100 × 2.84 = 232.88 tC/ha` — numerically valid since `1 g/cm³ × 1 cm × 1% = 1 tC/ha`, good! However, deriving deep 100cm mangrove sediment organic carbon linearly from surface optical NDVI (`0.6 × ndvi`) is scientifically uncalibrated without soil core ground-truth!)*
  4. Conformal uncertainty & Verra Precision Deduction (`uncertainty.py`): `RME = ((upper - lower) / 2) / point_estimate`; `discount = max(0, min(0.50, RME - 0.15))`.
- **Verdict:** Algebraic structure is thoughtful, but **entirely non-VVB-eligible** because (a) AGB comes from a synthetic-trained model, (b) SOC is linearly interpolated from NDVI without soil core calibration, and (c) counterfactual baselines in `baseline.py` are randomly synthesized via `np.random.normal`.

---

## 3. Unsupported Environmental, Certification & Government Claims Found Live

| Claim Observed | Location | Severity | Reality Confirmed in Audit |
|---|---|---|---|
| `PEOPLE'S REPUBLIC OF BANGLADESH · DOE Article 6 DNA · World Bank PMI Workstream B` | `src/views/platform/registry/RegistryHeader.jsx` (live `/platform/carbon-registry`) | **Critical** | No official DoE, MoEFCC, or World Bank authorization or live API credentials exist; data is static `registryData.js`. |
| `1M+ smallholder rural farmers` & `97% DIRECT PAYOUT` | `src/components/editorial/EditorialLanding.jsx` (live `/`) | **Critical** | Unverified aspirational marketing claims with zero live farmer ledger or payment settlement backend. |
| `AUDITED` & `Scope 1–3 Assured` & `Live Active` (for `East Delta University`) | `SaaSDashboard.jsx` (live `/platform/saas-dashboard`) | **Critical** | Contradicts its own `DEMO DASHBOARD` banner; Scope 3 is `NOT_INCLUDED` on `main`; metrics are hardcoded mock fixtures. |
| `ACTIVE IOT NODES: 12,408` / `SYSTEM: NOMINAL` / `450.2000 tCO2e MITIGATED TODAY` | `MRVDashboard.jsx` (live `/platform/mrv-dashboard`) | **Critical** | Directly contradicted on the same screen by `DISCONNECTED / OFFLINE` ESP8266 card. |
| `99.98% High Availability Uptime Guarantee with financial SLA` | `EditorialSections.jsx:162, 671` | **High** | Unbacked commercial SLA; live API backend (`carbonos-inference.onrender.com`) is currently unreachable. |
| `"engine": "DuckDB-Vectorized-OLAP"` | `inference/esg_rag/router.py:570`, `calculation_engine.py:72` | **High** | Pure Python dictionary loop; `duckdb` is neither imported nor installed. |
| `90K+ Active Users` / `10M+ tCO2e Reduced` / `~0ms Data Reconciliation` | `src/i18n.js:95-103` | **Medium** | Leftover fabricated claims in i18n dictionary (unused on `/` today, but still shipped in client bundle). |
| `50,000+ Readings / Hour` & `first end-to-end registry in South Asia` | `src/views/HowItWorks.jsx` (live `/how-it-works`) | **Medium** | Unsubstantiated throughput and market-first claims. |
