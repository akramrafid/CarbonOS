# 08 — Document Intelligence Architecture (Gates D–F)

## 1. Layered Offline-First Architecture

Phase 04A establishes a strict, modular, offline-first Document Intelligence layer that plugs into the existing CarbonOS Evidence Vault **without creating a duplicate ledger or modifying deterministic accounting formulas**:

```
Uploaded PDF / Image (in-memory only, <= 15 MB, magic-byte checked)
        │
        ▼
[1. Local Extraction Layer — existing]
  pdfplumber (digital PDF text + pdf_points bboxes)
  OR Local Tesseract ben+eng (300 DPI + image_pixels_300dpi bboxes + measured word confidence)
        │  Stored in `Bill.document` (words + bboxes + source)
        │  Retained original encrypted/stored separately -> safe PNG preview under PDFIUM_LOCK
        ▼
[2. Phase 04A Typed Adapter Layer — `doc_extraction_adapters.py` + `doc_extraction_contract.py`]
  - Adapter registry (`ADAPTERS`):
      • `baseline_profile_v1`           (exact unmodified `bill_extract.extract()`)
      • `candidate_a_token_norm_v1`     (experimental negative-control ablation)
      • `candidate_b_layout_guarded_v1` (promoted default)
  - Strict Pydantic v2 output (`extra="forbid"`, `human_verification_status="unverified"`,
    `human_review_required=True`, explicit `missing`/`invalid`/`ambiguous`/`abstained` states)
  - Tenant-scoped bounded LRU cache: `(org_id, bill_id, doc_sha256, profile_sig, method)`
  - Structured metadata-only logging (ZERO document text or extracted values in logs)
        │
        ▼
[3. Read-Only HTTP Contract — `bill_router.py`]
  - `GET /api/esg/document-intelligence/status` (`require("read")`)
  - `GET /api/esg/bills/{bill_id}/extraction-suggestions?method=...` (`require("read")`)
        │
        ▼
[4. Lazy-Loaded Evidence Vault Review UI — `ExtractionSuggestionsPanel.jsx`]
  - Dynamically imported (`next/dynamic(..., { ssr: false })`) inside `DocumentReview.jsx`
  - 0 KB added to initial `/platform/esg`, `/`, `/carbon-monitoring`, `/platform/marketplace` bundles
  - Highlights exact `bbox` on `SourceRegionMap` over server-rendered PNG
  - Optional prefill into explicit human-submitted `POST /api/esg/bills/{id}/values` (`require("write")`)
        │
        ▼
[5. Existing Verified Review & Deterministic Accounting Pipeline — UNCHANGED]
  Human confirm/correct/enter -> `POST /bills/{id}/post` (DRAFT) -> Second-person approval ->
  `accounting.py:calculate()` (exact Decimal + approved factors + IPCC Approach 1 uncertainty)
```

---

## 2. Core Modules & Strict Contracts

1. **`inference/esg_rag/doc_extraction_contract.py`**
   - `ExtractedFieldProposal` (`extra="forbid"`, `frozen=True`): enforces `parameter_key` dotted regex, control-char sanitization on `raw_text`, finite non-degenerate `bbox` (`0 <= x0 < x1`, `0 <= y0 < y1`), explicit `coord_space`, `human_verification_status: Literal["unverified"]`, `value=None` + mandatory `abstain_reason` on any non-extracted state, and `len(candidates_observed) >= 2` on `state="ambiguous"`.
   - `DocumentExtractionResult` (`extra="forbid"`, `frozen=True`): enforces `status` (`pending | running | succeeded | partial | failed | unavailable`), forbids extracted field values when `status in ("failed", "unavailable")`, enforces `human_review_required: Literal[True]`, and `real_world_accuracy_claim: Literal["NOT_EVALUABLE"]`.
   - `DocumentIntelligenceStatus` + `EngineCapabilityState`: reports local parser, Tesseract OCR (`check_tesseract_environment()`), Vision-LLM dual gate (`is_vision_llm_enabled()`), and `real_world_samples_count` honestly.

2. **`inference/esg_rag/doc_extraction_adapters.py`**
   - **Token splitting (`_split_inline_word`):** splits inline `key:value`/`key=value` and attached units/currency (`14400kWh`, `৳1,25,000/-`, `১২,৫০০কি.ও.ঘ.`) with proportional horizontal sub-word bounding boxes.
   - **Adaptive skew-tolerant row clustering (`_lines_adaptive`):** clusters by vertical center `cy = (y0 + y1) / 2` with tolerance `max(4.5, 0.85 * median_height)` to resist OCR skew/y-jitter.
   - **Cross-column anchor boundaries (`_next_anchor_index`):** prevents rightward scans from crossing into adjacent columns on multi-column rows.
   - **Strict dimensional unit validation (`_extract_unit_after`):** resolves EN/BN/currency unit aliases and validates against `bill_profiles.unit_dimension_ok()`; incompatible printed units emit `state="invalid"` (`UNIT_MISMATCH`).
   - **Unit-inclusive localization:** includes consumed unit tokens in value bounding boxes so human reviewers verify both figure and unit on the rendered PNG.
   - **Multi-occurrence conflict detection & OCR abstention:** emits `state="ambiguous"` with `candidates_observed` on conflicting duplicates, and `state="abstained"` when measured OCR confidence falls below per-field thresholds (`0.75–0.85`).
   - **Safe `UNKNOWN_PROFILE` bilingual fallback:** generates strictly review-only proposals with explicit warning `UNKNOWN_PROFILE_FALLBACK` when no approved utility profile matched.

3. **`inference/esg_rag/doc_eval_dataset.py` & `doc_eval_harness.py`**
   - Reproducible benchmark generator, authorized repo fixture loader, SHA-256 manifest, paired document bootstrap, deterministic accounting consistency check, and pre-registered promotion gate evaluator.
