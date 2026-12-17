# Phase 04B — Corpus Registry, Manifest Audit, and Versioned Ingestion (Gate C)

## 1. Exact Audit of `inference/esg_rag/corpus/official/manifest.json`

Direct inspection of `inference/esg_rag/corpus/official/manifest.json` and the filesystem confirmed **6 required official manifest entries**, of which **2 IPCC 2006 PDFs are present and SHA-256 verified** and **4 primary standards are missing (`AWAITING_OWNER_PDF`)**.

> **Manifest Precision Note:** Earlier informal commentary occasionally referred generically to "ISSB IFRS S2"; the actual manifest filenames verified on disk are `Bangladesh_Updated_NDC_2021.pdf`, `ECR_2023_Gazette_Official.pdf`, `GHG_Protocol_Corporate_Standard.pdf`, and `GHG_Protocol_Scope2_Guidance.pdf`. Phase 04A documentation was left untouched per Gate A; Phase 04B reports the exact manifest entries verbatim.

| # | Manifest Filename | Issuer & Edition | Jurisdiction | License / Use Rights | Disk & SHA-256 Status | Active Chunks (Tables) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `V2_1_Ch1_Introduction.pdf` | IPCC, 2006 Guidelines Vol. 2 Ch. 1 (`29` pages) | `GLOBAL` | IPCC Public Guidelines (`licensed=false` unrestricted public guidelines; canonical URL pinned) | **PRESENT & SHA-256 VERIFIED** (`e391cd4676d0891cd77f67d3bd76e0e6775386b468ce5ce7ebe2311a6ea1ac45`) | `90` (`25` table chunks) |
| 2 | `V2_2_Ch2_Stationary_Combustion.pdf` | IPCC, 2006 Guidelines Vol. 2 Ch. 2 (`47` pages) | `GLOBAL` | IPCC Public Guidelines (`licensed=false`; canonical URL pinned) | **PRESENT & SHA-256 VERIFIED** (`a25d9f96d7672df391b328de79d4cfd812c07fe79d5cf4a30d23d82d8f02985b`) | `133` (`54` table chunks) |
| 3 | `Bangladesh_Updated_NDC_2021.pdf` | MoEFCC, Updated NDC (August 2021) | `BD-NATIONAL` | Bangladesh Gov Public Domain / UNFCCC (`unfccc.int` URL recorded) | **`AWAITING_OWNER_PDF`** (absent on disk, `sha256=null`) | `0` |
| 4 | `ECR_2023_Gazette_Official.pdf` | MoEFCC, S.R.O. No. 53-Ain/2023 (ECR 2023) | `BD-NATIONAL` | Bangladesh Government Official Gazette (`doe.gov.bd` URL recorded; official verified PDF required) | **`AWAITING_OWNER_PDF`** (absent on disk, `sha256=null`) | `0` |
| 5 | `GHG_Protocol_Corporate_Standard.pdf` | WRI & WBCSD, Corporate Standard (Revised, 2004) | `GLOBAL` | **Copyrighted (`licensed=true`)** — owner-supplied authorized PDF required; do NOT redistribute in public repo | **`AWAITING_OWNER_PDF`** (absent on disk, `sha256=null`) | `0` |
| 6 | `GHG_Protocol_Scope2_Guidance.pdf` | WRI & WBCSD, Scope 2 Guidance (2015) | `GLOBAL` | **Copyrighted (`licensed=true`)** — owner-supplied authorized PDF required; do NOT redistribute in public repo | **`AWAITING_OWNER_PDF`** (absent on disk, `sha256=null`) | `0` |

### Official Readiness Classification
- **Overall Official Regulatory Corpus (`6/6`):** **`NOT_EVALUABLE`** (`4/6` primary standards missing).
- **Scoped IPCC Vol. 2 Ch. 1–2 Subset (`2/6`):** **`PARTIAL_OFFICIAL_IPCC_ONLY`** (`223` active chunks, `79` table chunks; `1,635,459` bytes on disk including manifest). Scoped IPCC questions are answered only with explicit incomplete-corpus disclosures; missing-standard questions return `unavailable_source` without ever silently backfilling from `demo`.

---

## 2. Isolated Demo Corpus (`namespace="demo"`)

The 5 demo fixture Markdown documents (`18,117` bytes total) are indexed strictly in the isolated `demo` namespace (`20` body chunks; metadata-only H1 title stubs excluded when `##` sections exist):

| Source ID | Filename | Corpus | Active Chunks (Tables) | File SHA-256 |
| --- | --- | --- | --- | --- |
| `demo_ghg_protocol_summary` | `ghg_protocol_standards.md` | `regulatory` | `5` (`0`) | `1ba4e501a8b16ac8b2b016f9289001af2b0f045bc844260b44babfa072b8164d` |
| `demo_bd_regulatory_summary` | `bangladesh_climate_regulatory.md` | `regulatory` | `4` (`0`) | `3da550e4d935ad876578f8633b0ca9e7a546a2383f4d99016a45fac1c5bbc0fa` |
| `demo_bd_grid_methodology` | `bd_grid_methodology.md` | `emission_factors` | `6` (`0`) | `f5a3368710065b6f2d1e91101a3da59ca6403b07d232dd8b95e200cd5bdce446` |
| `demo_ipcc_combustion_ar6_summary` | `ipcc_2006_combustion_and_ar6_gwp.md` | `emission_factors` | `3` (`2`) | `192deb6dbae983ced2d84115d8da2ef68febef34a9fd5e26bfc64981fb6fba18` |
| `demo_dexterity_textiles_profile` | `dexterity_textiles_demo.md` | `tenant_docs` | `2` (`2`) | `0130a4e168058fa1c0ffb178e132bab05dc4f5ede5ac843fa59646883d3b8fcc` |

- **Total Active Chunks (`official` + `demo`):** `243` (`223` official IPCC + `20` demo).
- **Pinned Corpus Manifest Fingerprint:** `35f47906473e151fdcb952ea71d7376bcd6f4586ed52135fd3d58ea0656040f3`.
- **Parser Version:** `carbonos.corpus_parser/04b.1`.

---

## 3. Versioned Ingestion Architecture (`inference/esg_rag/corpus_ingestion.py`)

1. **Strict Namespace Separation (`official`, `tenant_private`, `demo`, `experimental`):**
   - Non-demo tenants can read `official` + their own `tenant_private` (`tenant_id == principal.organization_id`) only; `demo` is forbidden.
   - `official_only=True` restricts queries strictly to `official` — never silently falls back to `demo`.
2. **Verbatim vs. Normalized Search Text Separation:**
   - `verbatim_text`: byte-faithful extracted text with exact `(char_start, char_end)` offsets and `chunk_sha256` — used for all user-facing quotes and citations.
   - `search_text`: normalized ONLY for indexing/scoring — applies Unicode NFC, converts Bangla digits `০-৯` -> `0-9`, repairs PDF kerning splits, and normalizes IPCC space-grouped thousands (`74 100` -> `74100`, `98 300` -> `98300`, `101 000` -> `101000`).
3. **Deterministic Section-Aware & Table-Aware Chunking:**
   - Filters PDF Table of Contents dot-leader pages and running page headers/footers.
   - Detects IPCC tables (`TABLE 1.2`, `TABLE 2.7`, etc.) and preserves multi-line row integrity with `is_table=True` and bounded overlap.
   - Excludes metadata-only Markdown H1 title stubs when `##` sections exist (validated during our single bounded validation refinement).
4. **Fail-Closed Ingestion & Lifecycle Operations:**
   - Verifies SHA-256 hashes against manifest (`SHA256_MISMATCH` fails closed).
   - Rejects missing files (`MISSING_FILE`), corrupt PDFs (`CORRUPT_PDF`), and image-only/scanned PDFs with zero extractable text (`SCANNED_OR_EMPTY_PDF`) instead of fabricating content.
   - Deduplicates repeated identical page payloads within a document.
   - Supports idempotent re-ingestion, versioned revision supersession (`superseded=True` on prior revision chunks), and tenant permission revocation (`revoke_tenant_document`).

## 4. Automated Ingestion Edge-Case Verification (`tests/test_esg_rag_corpus_ingestion.py`)

All 7 unit test methods pass offline in SQLite and PostgreSQL CI:
- Official manifest verification (`2/6` verified IPCC, `4/6` `AWAITING_OWNER_PDF`, `PARTIAL_OFFICIAL_IPCC_ONLY`).
- Deterministic idempotent re-ingestion & manifest fingerprint stability.
- Verbatim byte-fidelity vs. IPCC space-grouped / Bangla digit `search_text` normalization.
- Corrupt PDF, missing file, SHA-256 mismatch, and empty/scanned PDF fail-closed handling.
- Duplicate-page deduplication & revision supersession (old revision excluded from active search).
- Permission revocation and cross-namespace isolation (`demo` inaccessible to non-demo tenants).
- Minimal-runtime `pdfplumber` fallback when `pypdf` is absent (`inference/requirements-esg.txt` compatibility).
