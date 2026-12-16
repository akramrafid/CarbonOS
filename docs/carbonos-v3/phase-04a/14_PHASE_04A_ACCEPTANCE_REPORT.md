# 14 — Phase 04A Acceptance Report and Limitations Register

## 1. Gate-by-Gate Verification Matrix

| Gate | Requirement | Status | Key Evidence |
| --- | --- | --- | --- |
| **Gate A** | Baseline, ancestry, CI verification & security review | **PASS** | Verified `1b7de80` / `c366d2a` / `81085e8` ancestry & all 5 prior CI runs; fixed missing `Origin` allow-list on CORS-simple `POST /api/esg/demo/session`; added `upgrade/carbonos-v3-phase-04a` to `phase03-qa.yml`. |
| **Gate B** | Scientific capability inventory & threat model | **PASS** | Audited all AI/ML/OCR/RAG/accounting/dMRV/CV code & routes; documented full threat model (`02_AI_CAPABILITY_INVENTORY_AND_THREAT_MODEL.md`). |
| **Gate C** | Research, model/license review, dataset & corpus registries | **PASS** | Compared 7 approaches with licenses (flagged LayoutLMv3 NC & Surya GPL/weight friction); generated deterministic 48-doc EN/BN synthetic benchmark (`seed=20260401`, disjoint `val`/`test` families, SHA-256 `17e55b039296...`) + 4 `repo_fixtures`; SHA-256 verified `2/6` IPCC PDFs and kept `4/6` missing honest. |
| **Gate D** | Reproducible offline evaluation harness & strict typed contracts | **PASS** | Built `doc_extraction_contract.py` (`extra="forbid"`, `human_verification_status="unverified"`), `doc_eval_harness.py` (all required metrics, denominators, paired document bootstrap `B=1000`, accounting consistency), and `rag_eval_contract.py`. |
| **Gate E** | Deterministic baseline & bounded experiments (baseline + 2 candidates) | **PASS** (Synthetic Eval) / **`NOT_EVALUABLE`** (Real-World) | Executed on `val` first; rejected `candidate_a` (negative result: worse `FPR_neg = 1.0000` & `selective_risk`); refined unit-inclusive bbox on `val` after initial IoU gate rejection; froze & ran single held-out `test` (`candidate_b` `F1=1.0000`, `dF1=+0.2892 [+0.2068, +0.3891]`, `FPR_neg=0.0000`, `mean_iou=0.9441`, `7/7` rules passed). |
| **Gate F** | Review-only Evidence Vault integration | **PASS** | Added read-only `/document-intelligence/status` & `/bills/{id}/extraction-suggestions`, lazy-loaded `ExtractionSuggestionsPanel.jsx`, exact bbox highlight over safe server-rendered PNG, EN/BN i18n, real screenshots, and comprehensive security/RBAC/tenant/immutability/log tests. |
| **Gate G** | RAG baseline reproduction & Phase 04B–04D design briefs | **PASS** (Demo Baseline & Contract) / **`NOT_EVALUABLE`** (Official Corpus) | Reproduced `esg_rag.eval` (`demo`: `Hit@5=0.9322`, `MRR=0.8701`, `MRR_bn=0.8103`; `prod`: `NOT EVALUABLE`); froze `rag_eval_contract.py`; authored 04B, 04C, 04D handoff design briefs without implementing or claiming them. |
| **Gate H** | Performance & regression guards | **PASS** (with owner-approved interim ESG mobile guard) | Lazy-loaded both `DocumentReview` and `ExtractionSuggestionsPanel`; remote CI 36-run Lighthouse: desktop `97–100`, public/core mobile `94–100` (`LCP <= 1.66 s`), ESG mobile `87` (`LCP 3.93 s`, `TBT 75–119 ms`, `CLS 0`). |
| **Gate I** | Full regression & exact-SHA remote CI | **PASS** | All 3 workflows (`49793306874`, `49793306443`, `49793306561`) `success` on exact final code SHA `f85eace9e412e6afa2240e9f544c9922c5b84536` (`81.93%` mutation, `37/37` security modules, `434` Chromium E2E, `39` Firefox/WebKit E2E, `36` axe `0` violations). |

---

## 2. Explicit Separation of Verdicts

- **Phase 04A Engineering Acceptance:** **PASS**
- **Model Readiness by Capability:**
  - Document Intelligence (synthetic EN/BN challenge & repo YAML fixtures): **VALIDATED & PROMOTED AS REVIEW-ONLY DEFAULT (`candidate_b_layout_guarded_v1`)**
  - Document Intelligence (real-world production Bangladesh utility bills): **`NOT_EVALUABLE`** (`0` consented real samples)
  - Local Tesseract OCR (`ben+eng`) on live physical utility scans: **`NOT_EVALUABLE` for real-world CER/WER** (functional smoke `PASS` in Linux CI; `OCR_UNAVAILABLE` on Windows host without Tesseract binary)
  - Optional Vision-LLM Fallback: **`UNAVAILABLE` / DISABLED BY DEFAULT** (gated behind dual env + signed terms ref)
  - Climate Copilot RAG (demo corpus): **`EVALUATED_DEMO_ONLY`** (unchanged baseline; Bengali MRR trails English by `-0.1175`)
  - Climate Copilot RAG (official regulatory corpus): **`NOT_EVALUABLE`** (`2/6` IPCC PDFs present; `4/6` awaiting owner PDFs)
  - Anomaly Detection / Forecasting / Factor Matching / Optimization AI: **`NOT_IMPLEMENTED`** (Phase 04C/04D design briefs only)
- **Production Readiness:** **BLOCKED** — see Production Blockers Register below.

---

## 3. Limitations & Unresolved Production Blockers Register (Maintained Explicitly)

1. **Hosted Render Backend Recovery:** Render free/512 MB tier memory pressure vs live ESG + OCR + RAG workloads requires hosting tier decision/verification before live production traffic.
2. **Consented Real Bangladesh Utility Bills (`0` samples):** Required to move Document Intelligence real-world accuracy and Tesseract OCR calibration from `NOT_EVALUABLE` to `EVALUABLE`.
3. **Operator-Licensed Primary Regulatory Corpus (`4/6` PDFs missing):** GHG Protocol Corporate/Scope 2, ISSB IFRS S2, and Bangladesh national regulatory PDFs required before production Copilot RAG evaluation (Phase 04B).
4. **Approved Bangladesh Grid-Average Factor Sources & Second Approver:** Location-based Scope 2 for Bangladesh facilities continues to report `MISSING_FACTOR` until official source documents are supplied and second-person approved.
5. **Live Satellite / EO Credentials:** Copernicus CDSE and/or Google Earth Engine production credentials (and field plot calibration `>= 30` records for biomass fusion `vvb_eligible: false`).
6. **Infrastructure & Assurance Controls:** WORM/object-lock evidence storage, server-side malware scanning on uploads, PostgreSQL application vs migration DB role separation.
7. **Manual QA & Field Telemetry:** Real Safari testing on macOS/iOS, real screen-reader (NVDA/VoiceOver) walkthroughs, real-user Core Web Vitals field data (CrUX/RUM), and unresolved owner domain/contact/branding decisions.
