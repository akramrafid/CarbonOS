# 21 — Phase 04 (AI/ML) Handoff

Phase 03 stops here. Nothing below was started.

## State the AI/ML phase inherits

| Area | State at the end of Phase 03 | Where |
| :--- | :--- | :--- |
| Atlas server pipeline | UI consumes `/api/carbon/jobs/{id}`; results labelled by declared data source and model | doc 11 |
| Carbon model | Random Forest, `model_trained_on: synthetic-v1` unless recalibrated; fusion model gated below 150 real plots | `estimator.py`, `/api/carbon/settings` |
| Canopy height | GEDI L2A rh100 via Earth Engine only when configured; otherwise a recorded formula proxy | `satellite.py` |
| Copilot | Read-only RAG with citation hashes and injection guardrails; licensed official corpus **not loaded** | doc 10 |
| Evidence extraction | Model confidence shown apart from human review | doc 07 |

## Recommended Phase 04 scope (in priority order)

1. **Calibrate the carbon model on real plots** and record `model_trained_on` honestly; until then every server result
   reads "server estimate", never "measured".
2. **Uncertainty without an assumed band**: when the estimator returns no interval, the server currently derives RME and
   the conservative creditable volume from an assumed ±15 % band while storing the interval as null
   (`router.py`, `c_low_90`/`c_high_90`). Decide the method (report unknown, or a documented default) — an accounting
   decision for the owner.
3. **Credentialed EO integration tests** (Copernicus CDSE, Earth Engine) in an authorized environment, kept separate from
   the offline contract tests.
4. **Licensed official corpus** for the Copilot, then a real-corpus retrieval evaluation (the current eval harness is
   not evidence of real-corpus quality).
5. **Grid emission factor**: approve an official, licensed Bangladesh grid factor through the dual-control path.
6. Replace the browser default-factor estimate's uncited eco-zone ranges with cited tables, or retire it.
7. Rename the demo payload key `sylvera_rating` (demo-gated) to avoid implying a third-party rating.

## External blockers that remain visible

Hosted production backend; malware scanning of uploads; immutable evidence storage; database role separation;
approved grid factor; licensed official corpus; Copernicus/GEE credentials for live EO; actual Safari and screen-reader
testing. See doc 18 and doc 20.

## Phase 03-R note

**Phase 04 may begin** once the owner accepts the open mobile-performance item. Nothing in the AI/ML scope above
depends on it.

**Inherited changes:**

- Evidence documents are previewed as server-rendered page images (`document_preview.py`), and PDFium calls share
  `bill_extract.PDFIUM_LOCK`. Any new PDF or OCR work must take that lock.
- The seven security / scientific modules now gate esg-ci.
