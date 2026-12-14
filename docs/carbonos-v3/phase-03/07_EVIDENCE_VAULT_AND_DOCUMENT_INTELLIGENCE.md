# 07 — Evidence Vault and Document Intelligence

Commit `d8ebd0f`.

| Requirement (Task G) | Implementation | Verification |
| :--- | :--- | :--- |
| Document list, filters, pagination | Register with file hash, upload and posting state | `tests/js/evidenceVault.test.mjs` |
| Upload | Guided intake with its existing safeguards | Unchanged server checks |
| Preview | Retained original in a split pane; shown inline only when the server declares `application/pdf`, re-wrapped as a PDF blob so stored bytes can never render as HTML/SVG in the app origin (`fcfd55c`); other types are not previewed | server: magic-byte upload check, `application/pdf` + `attachment` + `nosniff` + CSP `sandbox` on `/api/esg/bills/{id}/document` |
| Source regions | Extracted values mapped in the extractor's own PDF-point coordinates; never rescaled; the view grows for larger pages | `evidenceVault.test.mjs` "regions keep the extractor coordinates and the view grows for larger pages" |
| Extraction confidence | Shown only where the model reports it, labelled model confidence | `evidenceVault.test.mjs` "model confidence is a percentage when present and absent otherwise" |
| Human review | Confirm / correct / reject through the existing review endpoint, which enforces write permission; changes to a non-OPEN period are refused server-side (`_open_period`, `inference/esg_rag/ledger.py:846`, HTTP 409) | `test_esg_authorization.py`; locked-period 409s in `test_esg_ledger.py:99-100`, `test_esg_restatement.py` |
| Reviewed vs assured | Only a person's confirmation, correction or entry counts as verified; this is internal review, **not independent assurance** | `evidenceVault.test.mjs` "only a person verifies a value: a 99% model confidence is still awaiting review" |
| Linked records, history | Posted documents list the ledger records they created; reviewers see history | `evidenceVault.test.mjs` "linked ledger records are found by the bill reference written when posting" |

Cross-tenant access: evidence authorization is server-side (`_check_source_document`, `inference/esg_rag/ledger.py:967`);
`test_esg_evidence_links.py` proves foreign and mis-owned document ids create no activity, metric or audit entry, and
that an empty visibility configuration fails closed. `test_tenant_isolation.py` covers the wider isolation (doc 19).

Not implemented, not claimed: malware scanning, immutable (WORM) storage — external blockers (doc 18).

## Phase 03-R update: preview isolation (`57fdfae`)

The "Preview" row above records the Phase 03 state, and that state was **not** safe enough. A `blob:` URL rendered in
an unsandboxed iframe runs with the application's origin, and the route's CSP and attachment headers do not apply to a
blob. Re-typing the bytes as `application/pdf` is not isolation. The preview now works as follows:

| Requirement | Implementation (Phase 03-R) | Verification |
| :--- | :--- | :--- |
| Preview | The server renders one page to a new PNG (`GET /api/esg/bills/{id}/document/pages/{n}`: PDFium without forms or JavaScript for PDFs, Pillow re-encode for scans). The workspace draws only that PNG. No iframe, object or embed; non-PNG responses fail closed | `test_esg_evidence_retention.py` (8 new API/unit tests), `phase03r-evidence-preview.spec.ts` (Chromium, Firefox, WebKit) |
| Source regions | Drawn over the page image in the page's coordinate space, as reported by the server (points, 300-DPI OCR pixels, or scan pixels) | rotated and non-Letter page test against pdfplumber |
| Download | Labelled "Download original file", authenticated, saved as an opaque `octet-stream`; name and type come from the bytes | `test_download_name_and_type_come_from_the_bytes_not_the_upload_name`, E2E blob-type check |
| Messages | Loading, not retained, cannot be shown here, download failed, and a note that links and embedded content are not active. All in English and Bangla | dictionary parity test |

**Lost inline functionality:** the browser's PDF viewer (text selection, search) is no longer shown inline; pages are
images. Full threat model, review findings and residual risk:
`docs/carbonos-v3/phase-03-recovery/01_EVIDENCE_PREVIEW_SECURITY.md`.
