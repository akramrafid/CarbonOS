# 08 — Security Architecture & Route-to-Permission RBAC Matrix

**Commits:** `99dce45` (`fix(security): harden authorization, tenant boundaries, and database ownership`)

---

## 1. ESG Role-Permission Model (`inference/esg_rag/auth.py`)

| Role | `read` | `write` | `review` | `admin` | `lock` | Notes |
|---|:---:|:---:|:---:|:---:|:---:|---|
| `org_owner` | Yes | Yes | Yes | Yes | Yes | Tenant owner; dual-control still blocks self-approval/self-locking (`created_by <> reviewed_by`). |
| `esg_admin` | Yes | Yes | Yes | Yes | Yes | Organization administrator. |
| `sustainability_controller` | Yes | No | Yes | No | Yes | Independent reviewer & period locker. |
| `auditor` / `external_reviewer` | Yes | No | Yes | No | No | Read-only + audit trail + review/assurance actions. |
| `data_contributor` / `facility_manager` | Yes | Yes | No | No | No | Draft entry & bill upload only; cannot approve, lock, manage members, or read audit trail. |
| `executive_viewer` | Yes | No | No | No | No | Read-only executive view; zero mutation endpoints permitted. |
| `supplier_collaborator` | No | No | No | No | No | Zero workspace access (fail-closed until supplier portal is implemented). |

---

## 2. Route-to-Permission Enforcement Matrix (Hardened in Phase 01B)

| Surface / Endpoint | Method | Router-Level Dependency | Service-Level Check | Tenant Isolation | Phase 01B Hardening |
|---|---|---|---|---|---|
| `/healthz`, `/readyz` | `GET` | Public | Real DB `SELECT 1` + storage check | N/A | Structured JSON logs, zero secret/stack leakage (`3ee16c7`) |
| `/api/esg/demo/session` | `POST` | Public (gated by `ESG_ACCESS_MODE` & rejected in `ESG_ENV=production`) | Isolated ephemeral tenant + rate limit | Dedicated demo `organization_id` | Single-flight dedup + `502` fail-closed validation on client (`13bebf8`) |
| `/api/esg/bill-parameters` | `POST` | **`Depends(require_admin_or_platform_operator())`** | `_scope()` checks `admin` or `platform_operator` | Org-scoped or platform-wide | **Upgraded from `require("read")` in `99dce45`** |
| `/api/esg/bill-parameters/{id}/approve` | `POST` | **`Depends(require_admin_or_platform_operator())`** | Dual-control (`approved_by <> created_by`) | Org-scoped or platform-wide | **Upgraded from `require("read")` in `99dce45`** |
| `/api/esg/bill-profiles` | `POST` | **`Depends(require_admin_or_platform_operator())`** | `_scope()` checks `admin` or `platform_operator` | Org-scoped or platform-wide | **Upgraded from `require("read")` in `99dce45`** |
| `/api/esg/bill-profiles/load-repository` | `POST` | **`Depends(require_platform_operator())`** | `principal.is_platform_operator` | Platform-wide (`organization_id=NULL`) | **Upgraded from `require("read")` in `99dce45`** |
| `/api/esg/bill-profiles/{id}/approve` | `POST` | **`Depends(require_admin_or_platform_operator())`** | Dual-control (`approved_by <> created_by`) | Org-scoped or platform-wide | **Upgraded from `require("read")` in `99dce45`** |
| `/api/esg/bills/upload` | `POST` | `Depends(limited("upload", "write"))` | Facility ownership + 15 MB cap + magic bytes | `organization_id` from JWT principal | **Added strict PDF/PNG/JPEG/TIFF/WEBP magic-byte check (`415`) in `99dce45`** |
| `/api/esg/bills/{id}/document` | `GET` | `Depends(require("read"))` | `_get()` tenant check + SHA-256 regex + `attachment` + `CSP: sandbox` | `uploads/<safe_tenant>/<sha256>` | Verified path-traversal safe & cross-tenant `404` |
| `/api/esg/bills/{id}/document` | `DELETE` | `Depends(require("write"))` | `_get()` tenant check + **LOCKED/RESTATED period check** | `organization_id` from JWT principal | **Blocks deletion (`409 Conflict`) if linked to `LOCKED`/`RESTATED` period (`99dce45`)** |
| `/api/esg/activities`, `/api/esg/periods/*` | `POST/PATCH` | `require("write")` / `require("review")` / `require("lock")` | Dual-control DB CHECK constraints + `source_document_id` validation | Composite `(organization_id, id)` FKs | Verified in `test_esg_evidence_links.py`, `test_esg_ledger.py` |
| `/api/esg/audit-trail` | `GET` | `Depends(require("review"))` | Append-only tenant audit log | `organization_id == principal.organization_id` | Verified contributor/viewer `403`, cross-tenant isolated |
| `/api/carbon/*` | `GET/POST` | `Depends(require("read"/"write"))` + rate limits | Ownership checks (`organization_id`, `user_id`) | Enforced per tenant | Verified in `test_carbon_security.py` |
| `/api/registry/*` (Django) | `GET/POST` | DRF JWT/session authentication | Tenant ownership filter | Enforced per tenant | Verified in `national_registry_bridge/tests.py` |

---

## 3. Production Security Headers & Upload Storage Caveats

- **Production CSP (`vercel.json`):** Removed `http://127.0.0.1:*`, `http://localhost:*`, `ws://127.0.0.1:*`, and `ws://localhost:*` from `connect-src` (`99dce45`), leaving `connect-src 'self' https: wss:;`.
- **Upload Storage Honesty Note:** Local content-addressed retention (`document_store.py`) supports optional AES-256-GCM encryption at rest (`ESG_STORAGE_ENCRYPTION_KEY`, mandatory in production when `ESG_RETAIN_SOURCE_DOCUMENTS=true`), strict magic-byte validation (`415`), filename sanitization, and `Content-Security-Policy: sandbox` downloads. **ClamAV antivirus scanning and S3 Object Lock (WORM) are NOT currently configured in this repository** and remain deployment prerequisites before handling sensitive production customer files at scale.
