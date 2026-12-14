# 01 — Evidence Vault preview security (Phase 03-R, item B)

**Status: FIXED and verified** (commits `57fdfae`, `23420041` typecheck follow-up). Independent review performed by an
automated security-review agent on the uncommitted diff; its findings and their disposition are below. No human
security review took place.

## Finding

`src/views/platform/esg/evidence/DocumentReview.jsx` fetched a tenant-uploaded document with the user's bearer token,
created a `blob:` URL from it and rendered it in an **unsandboxed `<iframe>`**. A `blob:` URL inherits the creating
page's origin, and the document route's own `Content-Security-Policy: sandbox`, `attachment` and `nosniff` headers do
not carry over to a blob. `fcfd55c` only re-wrapped the bytes as `application/pdf`, which is not isolation. The
server also labelled every retained file `application/pdf`, including PNG/JPEG/TIFF/WebP scans.

No exploit was demonstrated, and none is claimed. Rendering of an `application/pdf` blob depends on the browser's PDF
viewer (Chromium's is out of process). The point of the fix is that the application's safety no longer depends on it.

## Threat model and outcome

| Threat | Before | After | Evidence |
| :--- | :--- | :--- | :--- |
| Malicious tenant upload (polyglot PDF/HTML, PDF JavaScript, OpenAction) | Bytes rendered in an app-origin frame | Only a server-rendered PNG is drawn; the bytes never render in the app | API test `test_page_preview_of_an_active_polyglot_pdf_returns_pixels_only`; browser canary in 6 projects |
| Incorrect MIME metadata / tampered storage or proxy response | Client trusted `blob.type` | The client draws only `image/png` responses with positive coordinate headers; anything else fails closed | E2E `fails closed when the preview response is not the server's PNG` (mocked response, labelled as such) |
| Malformed, unknown, SVG/HTML, decompression-bomb, over-limit files | Not applicable | `PreviewUnavailable` → 422 | `DocumentPreviewRenderingTest` (6 tests), API `test_page_preview_fails_closed` |
| Active document content | Browser-dependent | PDFium renders with no form/JavaScript support (`may_draw_forms=False`, no `init_forms`); Pillow re-encodes raster pages, which drops trailing payloads | unit tests; review note: no V8/XFA in pypdfium2 wheels (not binary-inspected) |
| Cross-tenant retrieval | 404 (unchanged) | 404 on the new route too: `_get` filters by organisation, and `read_document` is tenant-scoped | `test_page_preview_fails_closed` (user-b → 404) |
| Unauthorised / expired session | 401 | 401 | same test (no session → 401) |
| Download reaching the desktop as an executable type | Saved with the uploader's extension (e.g. `.hta`) | Extension and media type come from the bytes (`invoice.hta` starting `%PDF-` is saved as `invoice.pdf`); the client saves it as an opaque `application/octet-stream` blob | `test_download_name_and_type_come_from_the_bytes_not_the_upload_name`; E2E records blob types |
| Resource exhaustion | n/a | Page ≤ 20, pixel ≤ 40 M checked before decode, longest edge ≤ 1600 px, JPEG `draft` decode; one render at a time per process (`PDFIUM_LOCK`, shared with OCR); 503 + `Retry-After` instead of queueing; `preview` rate limit 60/min per user | `test_page_limit_bomb_and_busy_renderer_fail_closed`, `test_page_preview_refuses_rather_than_queues_when_the_renderer_is_busy`, `test_page_preview_is_rate_limited` |

## Response headers (verified on actual responses in tests)

- **`GET /api/esg/bills/{id}/document/pages/{n}`:** `image/png`, `Content-Security-Policy: default-src 'none'; sandbox`,
  `X-Content-Type-Options: nosniff`, `Cache-Control: private, no-store`, plus `X-Page-Count` and `X-Coord-Width/Height`
  (exposed through CORS in `esg_app.py` and `main.py`).
- **`GET /api/esg/bills/{id}/document`:** detected media type, `attachment; filename="<stem>.<detected ext>"`,
  `CSP: sandbox`, `nosniff`, and `Cache-Control: private, no-store` (new).

## Behaviour preserved

- **Source-region highlights** are drawn over the actual page image in the extractor's own coordinate space. That
  space is PDF points for text PDFs, 300-DPI pixels for OCR'd PDFs and image pixels for scans. Rotated (90°/270°) and
  non-Letter pages match pdfplumber's dimensions (`test_rotated_and_non_letter_pages_use_the_text_extractor_space`).
- **Review workflow** (confirm / correct / reject, RBAC, locked-period refusals) is unchanged. The server-side tests
  for those paths still pass (`test_phase01b_security_rbac.py`, `test_esg_bill_hardening.py`).
- **Messages:** preview, fallback and download messages are in English and Bangla (dictionary parity test passes).
- **Lost functionality, stated honestly:** the browser's own PDF viewer (text selection, search, zoom in the viewer)
  is no longer available inline. Pages are images, and the original stays one click away as a download.

## Browser results (`tests/e2e/phase03r-evidence-preview.spec.ts`, local)

12/12 passed across desktop, tablet and mobile Chromium, desktop Firefox, and desktop and mobile WebKit. The download
step is **NOT EVALUATED in Firefox**. Playwright's Firefox build fails any `fetch()` whose response carries
`Content-Disposition: attachment`. I reproduced this with a four-header test server outside CarbonOS: `/attach` and
`/both` failed, while `/plain` and `/sandbox` returned 200. Real Firefox was not available. The isolation assertions
still run in Firefox. WebKit is not Safari.

## Independent review findings and disposition

| Severity | Finding | Disposition |
| :--- | :--- | :--- |
| HIGH | PDFium called concurrently from the thread pool (not thread-safe) | Fixed: `bill_extract.PDFIUM_LOCK` held by preview and OCR rendering |
| MEDIUM | Download kept the uploader's extension (polyglot `.hta`) | Fixed: extension and media type derived from the bytes |
| MEDIUM | No time bound on rendering; raster peak memory | Partly fixed: single-render lock with 10 s acquisition, 503 instead of queueing, `draft` + `thumbnail` before RGB copy. **Residual:** a hostile PDF can hold the renderer for as long as PDFium takes (no in-thread timeout). The upgrade path is a subprocess with wall-clock and memory limits (recorded as a code `shortcut:` comment) |
| MEDIUM | Audit row per page and per-process rate limit | Rate lowered to 60/min. Per-page audit kept deliberately (every read of evidence content is auditable). The per-process bucket is a known limit with more than one worker |
| LOW | `DecompressionBombError` escaped as 500; MPO JPEGs rejected; audit hash from the filename; `/document` cacheable | All fixed |
| LOW | Any 404 shows "not retained" | Accepted: the UI only requests pages within `X-Page-Count` |
| Test gap | Old-code canary could not fail on Chromium's viewer | The E2E asserts no `iframe`/`object`/`embed` in the review, which fails on the old code |

## Residual risk and separate production gates

- **Shared process:** PDFium (native code) now parses tenant PDFs for previews, in the API process that holds the JWT
  secret and storage key. Text-only PDFs were previously parsed only by pdfplumber (pure Python); scanned PDFs already
  went through PDFium.
- **Not addressed here:** malware scanning of uploads and immutable (WORM) evidence storage remain separate production
  gates. Neither is claimed.
