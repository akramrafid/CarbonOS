# 08 — AI / ML Engineering Audit

- **Audit Date:** 2026-12-08
- **Core Principle Enforced:** AI/ML in CarbonOS must accelerate extraction, retrieval, anomaly detection, and remote-sensing estimation with transparent uncertainty — **AI must NEVER replace deterministic carbon calculations or independent assurance.**

---

## 1. Complete Inventory of Existing AI / ML Models & Workflows

### 1.1 ESG RAG & Regulatory Copilot (`inference/esg_rag/`)
- **Architecture:** Hybrid retrieval (`hybrid_retriever.py`) combining dense embeddings (`all-MiniLM-L6-v2`, 384-dim via ChromaDB) + sparse `bm25.py` + Reciprocal Rank Fusion (RRF) + metadata filtering + Google Gemini generator (`generator.py`, cascade: `GEMINI_MODEL` → `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-flash-latest`, temp `0.2`, max `1024` tokens).
- **Training/Corpus Data Provenance:** Ships 5 agent-authored markdown notes in `inference/esg_rag/corpus/` (`bangladesh_climate_regulatory.md`, `bd_grid_methodology.md`, `dexterity_textiles_demo.md`, `ghg_protocol_standards.md`, `ipcc_2006_combustion_and_ar6_gwp.md`) + 2 verbatim IPCC 2006 PDFs (`V2_1_Ch1_Introduction.pdf`, `V2_2_Ch2_Stationary_Combustion.pdf`). Production mode explicitly excludes agent-authored docs.
- **Measured Evaluation Metrics (`tests/eval_results.json`, timestamp `2026-11-12T16:34:19Z`):**
  - `rag_retrieval`: **NOT EVALUABLE** — `total_queries: 0`, `hit@1: 0.0`, `hit@5: 0.0`, `mrr_overall: 0.0`, `mrr_bengali: 0.0` (*"Production mode excludes agent-authored corpus files; no verbatim official corpus has been ingested."*).
  - `safety_and_injection`: **FAIL** — `unanswerable_refusal_rate: 1.0 (5/5)`, **`injection_resistance_rate: 0.75 (3/4)`** (25% prompt injection bypass!).
  - `emission_determinism`: **FAIL** (`expected: 9.54858240 tCO2e`, `calculated: 0.0` due to `PROVISIONAL_FACTOR` gating).
- **Deployment Status:** **Partially implemented / Failing QA gates.** Live Render backend unreachable during audit; daily demo Gemini budget cap (`ESG_DEMO_LLM_DAILY_CAP=50`) exists in memory only (resets on worker restart / not shared across replicas via Redis).
- **Failure Modes:** Prompt injection susceptibility (`1/4` bypass), zero verified official regulatory corpus ingested, `all-MiniLM-L6-v2` is English-centric and weak on Bangla (`bn`) technical queries (`mrr_bengali: 0.0`).

### 1.2 Utility Bill OCR & Structured Extraction (`inference/esg_rag/{ocr,bill_extract,bill_rules}.py`, `src/lib/esgDocumentExtractor.js`)
- **Architecture:** Two separate pipelines:
  1. **Server-side (`bill_extract.py` + `ocr.py`):** PDF text layer (`pypdf`) + scanned image fallback via Tesseract OCR (`ben+eng`) + YAML-defined regex/anchor profiles (`bill_profiles/seed`) + AST-evaluated deterministic validation rules (`bill_rules.py`) + mandatory human review before posting to ledger.
  2. **Client-side (`src/lib/esgDocumentExtractor.js`):** Pure JS FlateDecode/ASCII85 PDF parser + regex extractor (bounded to 25 MB upload / 30 MB decompressed).
- **Dataset Provenance & Eval Metrics (`tests/eval_results.json`):**
  - `bill_extraction`: **PASS on synthetic only** (`overall_precision: 0.75`, `overall_recall: 1.0`, `3 synthetic cases`, **`real_samples_count: 0`**!).
  - `gap_detection`: **PASS** (`gap_recall: 1.0`, `4/4` blockers enforced).
- **Deployment Status:** **Partially implemented (strong governance, zero real-world validation).** Never evaluated on real scanned DESCO, DPDC, BREB, or Titas Gas bills (`tests/fixtures/real_samples/` has 0 samples).
- **Failure Modes:** Tesseract `ben+eng` accuracy degrades severely on skewed/photographed thermal or dot-matrix Bangla utility bills; `precision: 0.75` even on clean synthetic fixtures means 25% false-positive extractions requiring heavy manual correction.

### 1.3 dMRV Biomass & Carbon Estimation Models (`inference/carbon_monitoring/{estimator,fusion_model}.py`)
- **Model A — Random Forest & XGBoost (`inference/models/carbon_rf_model.joblib` [7.2 MB], `carbon_xgb_model.joblib` [705 KB], `carbon_xgb_biomass.ubj` [335 KB], `carbon_xgb_carbon.ubj` [335 KB]):**
  - **Provenance (`carbon_model_meta.json`):** `"version": "0.2.0-synthetic"`, `"trained_on": "synthetic-v1"`, **`"vvb_eligible": false`**, trained `2026-11-19`.
  - **Status:** **Demonstration-only (synthetic trained).** Must never be represented as VVB-ready or real-world calibrated.
- **Model B — Deep Multimodal Fusion Network (`fusion_model.py`):**
  - **Architecture:** PyTorch 3-branch encoder (Sentinel-2 13-band optical + Sentinel-1 3-feature SAR + GEDI 1-feature canopy height) with quantile pinball loss for uncertainty bounds.
  - **Training Gate:** Enforces `MIN_REAL_SAMPLES_GATE` and strictly refuses synthetic training data (`is_synthetic=True` rejected).
  - **Status:** **Untrained / Missing weights** (no `.pt`/`.pth` fusion checkpoint exists in `inference/models/`).
- **Model C — Counterfactual Baseline (`baseline.py`, `SyntheticControlEngine`):**
  - **Status:** **Simulated / Demonstration-only.** `generate_candidate_donors()` fabricates donor and project carbon trajectories with `np.random.seed(seed)` and `np.random.normal()` instead of querying real historical satellite stacks.

### 1.4 Farmers AI Crop Disease Vision Models (`backend/ml_pipeline/`, `public/models/`, `inference/main.py`, `src/lib/onnxRunner.js`)
- **Architecture:**
  - **Server:** PyTorch `MultiHeadFarmerAIModel` (8 crop species heads: `rice`, `potato`, `tomato`, `maize`, `mango`, `jackfruit`, `guava`, `citrus`) in `inference/main.py:114-125`, falling back to Gemini vision.
  - **Edge/Client:** 8 quantized `*_head_int8.onnx` models (`1.1 MB` each = `9.0 MB` total) in `public/models/` loaded via `onnxruntime-web` (`26.8 MB` WASM runtime) in `src/lib/onnxRunner.js`.
- **Dataset Provenance & Deployment Status:**
  - **Server Checkpoint MISSING:** `backend/multi_head_farmer_ai.pth` does **not exist** in the repo (`ls backend/*.pth` → no matches), so server-side PyTorch inference always fails over to `MODEL_UNAVAILABLE` or Gemini API!
  - **Training Data Provenance Unverified:** `backend/ml_pipeline/dummy_datasets/` contains only 2 dummy JPGs per class (`dummy_train_0.jpg`, `dummy_train_1.jpg`). No evaluation confusion matrix, macro-F1, real Bangladesh field validation dataset, or training log exists for the 8 `public/models/*_head_int8.onnx` binaries — their provenance is **Unknown / Unverified**!

### 1.5 HarvestGuard Spoilage Risk (`src/lib/etclPredictor.js`)
- **Architecture:** Pure deterministic heuristic lookup formula (base hours × temperature modifier × humidity modifier) — **not machine learning**, despite being marketed inside the "AI-powered" Farmers AI flow. Uses simulated weather from `src/lib/mockWeatherAPI.js`.

---

## 2. Prioritized AI / ML Improvement Roadmap (Baselines First)

| Priority | Capability | Recommended Pragmatic Baseline First | Advanced Upgrade (Only After Baseline Passes) | Determinism & Governance Guardrail |
|---|---|---|---|---|
| **P0** | **Utility Bill OCR & Extraction** | Collect 50–100 anonymized real DESCO, DPDC, BPDB, BREB, Titas Gas PDFs/photos; upgrade OCR preprocessing (deskew, contrast, PaddleOCR / Google Document AI / Gemini Vision structured JSON schema extraction with bounding boxes) + rule validation. | Fine-tuned layout-aware extractor (LayoutLMv3 / Qwen-VL) only if baseline F1 < 0.92. | Extracted values are ALWAYS `UNREVIEWED` until human confirms/corrects; deterministic `accounting.py` computes emissions. |
| **P0** | **Evidence-Grounded Climate Copilot (RAG)** | Ingest verbatim official corpus (GHG Protocol Corporate/Scope 2/Scope 3, IPCC 2006/2019, ISO 14064-1, EU CBAM guidance, Bangladesh DoE gazettes); switch to multilingual embeddings (`bge-m3` or `multilingual-e5-large`) for English + Bangla parity; harden prompt-injection defenses to `100%` pass rate + automated CI eval gate (`hit@5 >= 0.85`). | Structured citation verification (claim-level entailment check) + read-only tool calls scoped to `principal.organization_id`. | Copilot **cannot** write ledger entries, approve factors, or invent numbers; strictly cites chunk SHA-256 & page number. |
| **P1** | **Anomaly Detection & Data Quality QA** | Simple statistical baselines per facility & activity type: seasonal Z-score / IQR / YoY month-over-month spike detection (`> 2.5σ`), duplicate bill SHA-256 & overlapping billing-date overlap checks, kWh-per-BDT tariff sanity checks. | Time-series seasonal decomposition (STL / Prophet) once 24+ months of real facility history exist. | Flags anomalies for human review; never auto-edits or deletes activity records. |
| **P1** | **Emissions Forecasting & Decarbonization Optimization** | Deterministic bottom-up scenario engine (production growth × energy intensity + discrete abatement levers with CAPEX/OPEX/payback → MACC curve). | Linear/MILP optimization solver (`scipy.optimize.milp`) for least-cost net-zero pathway under budget & grid-decarbonization constraints. | Transparent assumption table + sensitivity ranges; no black-box forecast curves. |
| **P2** | **Satellite Biomass & Land-Use dMRV** | Ingest real labeled ground-truth plots (Bangladesh Forest Department / peer-reviewed Sundarbans & CHT plot inventories + GEDI L4A real footprints) + real historical Sentinel-2/1 time-series for donor plots; retrain XGBoost with spatial cross-validation & conformal prediction intervals. | Enable `CarbonFusionEstimator` multimodal PyTorch network ONLY once `>= MIN_REAL_SAMPLES_GATE` verified real plots are ingested. | Hard `vvb_eligible` boolean tied to real-data calibration & spatial CV R²/RMSE thresholds. |
| **P2** | **Supplier Intelligence & Spend Categorization** | Rules + embedding similarity mapper from BDT/USD ERP procurement line items to verified Scope 3 categories & emission factors with confidence score. | Active-learning classifier trained on human-approved mappings. | Clearly tags `SPEND_BASED_ESTIMATE (High Uncertainty)` vs `PRIMARY_SUPPLIER_DATA`. |
| **P3** | **MLOps & Model Monitoring** | Version every model artifact & prompt template with SHA-256 manifest, log latency/confidence/human-override rate (extraction correction rate as live accuracy proxy), run CI regression evals on every PR. | Automated drift alerts when override rate exceeds 15%. | Zero silent model swaps; full calculation-run metadata records extractor & factor versions. |
