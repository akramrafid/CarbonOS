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
