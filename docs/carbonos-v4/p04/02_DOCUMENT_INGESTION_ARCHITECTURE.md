# 02. Document ingestion

## The path of a document

```
person            web service              reading service            reviewer           ledger
  | describe  →   DRAFT
  | file      →   check, scan, encrypt, store
  |               UPLOADED  (the table is the queue)
  |                          →   PROCESSING: child process reads the file
  |                              EXTRACTED → NEEDS_REVIEW
  |                                             →   check values, APPROVED or REJECTED
  |                                                      person posts the bill → draft activity
  |                                                      second person approves the activity
```

Two services share one image and one database. The web service never runs OCR and never waits for it. The reading service has no network port. There is no message broker: a row in `esg_evidence_document` is the queue entry, so nothing is lost when a process stops.

| Part | File |
|---|---|
| Rules and status changes | `inference/esg_rag/evidence_service.py` |
| Addresses | `inference/esg_rag/evidence_router.py` |
| Reading service | `inference/esg_rag/document_worker.py` (`python -m esg_rag.document_worker`) |
| Child process that opens a file | `inference/esg_rag/document_reader.py` |
| Malware scan | `inference/esg_rag/malware_scan.py` |
| Table and database rules | `inference/esg_migrations/versions/0018_*` |

## Status changes

| From | Allowed next |
|---|---|
| DRAFT | UPLOADED, ARCHIVED |
| UPLOADED | PROCESSING, ARCHIVED |
| PROCESSING | EXTRACTED, NEEDS_REVIEW, or back to UPLOADED when the reader stopped |
| EXTRACTED | NEEDS_REVIEW |
| NEEDS_REVIEW | APPROVED, REJECTED |
| APPROVED, REJECTED | SUPERSEDED, ARCHIVED |
| SUPERSEDED | ARCHIVED |
| ARCHIVED | nothing |

One function, `_move()`, changes the status. It changes the row only if the status is still the one that was read, and it writes one audit event. The reading service can go no further than NEEDS_REVIEW.

**Approval needs a second person.** The approver may be neither the uploader nor the person who checked the values. The database itself refuses an approval by the uploader (`ck_esg_evidence_document_dual_control`).

## What is stored about every document

| Required by the brief | Column |
|---|---|
| Organization, facility | `organization_id`, `facility_id` (required for bills) |
| Type, and the type its words suggest | `document_type`, `suggested_type` (shown, never applied) |
| Origin, uploader, time | `origin`, `source_note`, `uploaded_by`, `created_at` |
| Hash | `sha256` |
| Classification | `sensitivity`, "confidential" unless changed |
| Reader version | Reader and Tesseract version, stored with the result |
| Review status and reviewer | `status`, `reviewed_by` |
| Retention | `file_status` |
| Version | `version`, `supersedes_id` |
| Reporting period | `period_start`, `period_end` |
| Language | `language` |
| Malware scan | `scan_status` |

## Inputs

| Input | State |
|---|---|
| PDF with text, PDF from a scanner, mixed PDF | Read; up to 20 pages |
| Missing OpenCV or Tesseract | A digital PDF is still read; for a scan the page says that text recognition is missing |
| JPEG, PNG, WEBP, multi-page TIFF | Read; the turn stored by a phone is respected |
| Pages turned by 90, 180 or 270 degrees, skewed by a few degrees | Read |
| English, Bangla, mixed | Read. Fully Bangla numbers nearly always need a person: see [04](04_OCR_DATASET_AND_EVALUATION.md) |
| Electricity, gas, fuel and refrigerant records | Values are proposed |
| Renewable records, meter readings, supplier declarations, factor sources, compliance documents | Text is read and searchable after approval. **No values are proposed for them** |

## Protection and limits

| Risk | Answer |
|---|---|
| Wrong file type | The first bytes decide, not the name |
| Large files | 15 MB for a file, 20 pages, 20,000 words, 40 megapixels |
| A file that crashes or loops | Child process with 180 s and 1.5 GB (Linux) and no secret in its environment. It is stopped together with everything it started |
| Too many files | 20 waiting per organization, then `QUEUE_FULL`; a limit of uploads per minute |
| Reader stops half-way | After 600 s another one takes the file; after three attempts a person gets it |
| Malware | ClamAV must answer "OK". Without a scanner production refuses the upload; a demonstration stores `NOT_SCANNED` and shows it |
| Hostile names and paths | Files are stored under their hash; the name is only text |
| Opening an original | The page is drawn again as a picture; the uploaded file never opens in the browser |
| Foreign organization | Answer 404, and row-level rules in PostgreSQL. See [10](10_SECURITY_AND_PRIVACY_AUDIT.md) |

**No ClamAV service was running here.** The connection was tested against a small server that speaks the same protocol. A real scanner on a real server is NOT EVALUATED.

Refusals carry a stable code in `X-Error-Code`, for example `DUPLICATE_FILE` or `SCANNER_UNAVAILABLE`. The page words each code in English and Bangla.

Tests: `tests/test_esg_p04_documents.py`, `tests/test_esg_p04_reading.py`, `tests/e2e/p04-documents.spec.ts`.
