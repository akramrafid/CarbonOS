# 09 — Evidence Vault Integration and Human Review Workflow (Gate F)

## 1. Reuse of Existing Authorized Workflows

Phase 04A integrates cleanly into the existing Evidence Vault (`src/views/platform/esg/evidence/`) without duplicating upload pipelines, review endpoints, or ledger models:
- **Document Upload & Retention:** Unchanged (`POST /api/esg/bills/upload` with magic-byte validation, 15 MB cap, duplicate SHA-256 409 check, optional encrypted retention).
- **Safe Page Preview Isolation:** Unchanged (`GET /api/esg/bills/{id}/document/pages/{page}` server-rendered PNG under `PDFIUM_LOCK`, `CSP: default-src 'none'; sandbox`, zero `<iframe>`/`<object>`/`<embed>` on the app origin, authenticated `attachment` download fallback).
- **Review-Only Extraction Suggestions:** Served via two new read-only endpoints in `inference/esg_rag/bill_router.py`:
  - `GET /api/esg/document-intelligence/status` (`require("read")`)
  - `GET /api/esg/bills/{bill_id}/extraction-suggestions` (`require("read")`, allow-listed `?method=`)
- **Explicit Human Confirmation / Entry:** Clicking **"Prefill entry"** on an unverified suggestion (eligible only when `canWrite && billStatus !== 'POSTED' && state === 'extracted'` and no live value already exists) opens an editable manual entry form that posts to the existing `POST /api/esg/bills/{bill_id}/values` endpoint **only** upon explicit human submission.

---

## 2. Frontend Components & Bundle Isolation

| File | Role | Performance / Bundle Guarantee |
| --- | --- | --- |
| `src/views/platform/esg/evidence/ExtractionSuggestionsPanel.jsx` | Review-only proposals table (`extracted`/`missing`/`invalid`/`ambiguous`/`abstained`), provenance strip, engine readiness strip, manual-entry confirmation form | **Lazy-loaded** via `next/dynamic(() => import('./ExtractionSuggestionsPanel'), { ssr: false })` inside `DocumentReview.jsx` (**0 KB** added to initial `/platform/esg` chunk) |
| `src/views/platform/esg/evidence/DocumentReview.jsx` | Wires lazy `ExtractionSuggestionsPanel` and `locateSuggestion()` callback to jump page & highlight source bbox | Stays concise (`243` lines), preserves all existing preview fail-closed checks |
| `src/views/platform/esg/evidence/SourceRegionMap.jsx` | Renders optional dashed `[data-suggestion-highlight]` box in exact extractor coordinates over server-rendered PNG | Zero coordinate rescaling; preserves safe `<image href="blob:...">` PNG-only rendering |
| `src/views/platform/esg/evidence/evidenceModel.js` | Pure helpers `formatSuggestionConfidence()` and `isManualEntryEligible()` | Unit-tested in `tests/js/evidenceSuggestions.test.mjs` |
| `src/content/workspace/workspaceI18n.js` | 22 new matching EN & BN translation keys under `workspace.evidence.*` | 100% EN/BN key parity verified by `tests/js/workspaceShell.test.mjs` and `evidenceSuggestions.test.mjs` |
| `src/lib/esgOfflineHandler.js` | Honest `status: "unavailable"` response in offline browser sandbox | Never fabricates extraction suggestions when backend is disconnected |

---

## 3. Verified Real Evidence Vault Screenshots (EN + BN, Dark + Light)

Captured directly by `tests/e2e/phase04a-evidence-suggestions.spec.ts` against the live Next.js production build and isolated FastAPI ESG backend with document retention enabled (`PHASE04A_CAPTURE_SCREENSHOTS=1`):

- **English Dark (`1440×1080` full page):** `docs/carbonos-v3/phase-04a/screenshots/evidence-suggestions-en-dark.png`
  - Shows server-rendered PNG of synthetic utility bill with dashed `[data-suggestion-highlight]` box aligned directly on `SYN-*` account token, `Extraction suggestions (review only)` with `candidate_b_layout_guarded_v1 v1.0.0`, explicit `Unverified — human confirmation required` badge, `demand.kw.max` honestly flagged `Missing in document / MISSING_VALUE` (zero hallucinated `125000`), and `Local engine availability & evaluation scope` explicitly reporting `Real-world utility bill accuracy: NOT EVALUABLE`.
- **English Light (`1440×1080` full page):** `docs/carbonos-v3/phase-04a/screenshots/evidence-suggestions-en-light.png`
- **Bangla Light (`1440×1080` full page):** `docs/carbonos-v3/phase-04a/screenshots/evidence-suggestions-bn-light.png`
  - Shows full localized Bangla review UI (`উদ্ধৃতি প্রস্তাবনা (শুধু পর্যালোচনার জন্য)`, `যাচাইবিহীন প্রস্তাবনা`, `নথিতে অনুপস্থিত`, `পৃষ্ঠা 1 দেখুন`, `মান পূরণ করুন`, and `বাস্তব ইউটিলিটি বিলের নির্ভুলতা: মূল্যায়নযোগ্য নয়`).
- **Bangla Dark (`1440×1080` full page):** `docs/carbonos-v3/phase-04a/screenshots/evidence-suggestions-bn-dark.png`

---

## 4. Accessibility & Dual-Theme Verification

- Local `axe-core` audit (`scripts/audit_phase02_axe.mjs`): `/platform/esg` and `/platform/esg?section=evidence` in both `dark` and `light` themes returned **0 critical/serious violations**.
- Design contract & color audits: `npm run check:colors` (**0 raw hex literals**), `npm run check:contrast` (**74/74 token pairs `>= 4.5:1`**), `python -m orchestrator.cli frontend-check --area all` (**ALL `[OK]`**), `Phase 8 Copy Slop` (**0 banned buzzwords**).
