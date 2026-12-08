# 12 — Enterprise Architecture Proposal

- **Audit Date:** 2026-12-08
- **Guiding Constraint:** **Preserve what works.** Do NOT rewrite the recently migrated **Next.js 16 App Router** frontend or the rigorous **FastAPI + SQLAlchemy (`inference/esg_rag`)** deterministic accounting core into a trendy new stack. Instead, eliminate architectural fragmentation, consolidate data ownership, and add true enterprise infrastructure primitives.

---

## 1. Architectural Assessment Matrix (Current vs Target Enterprise Requirements)

| Enterprise Capability | Current State (Verified) | Target CarbonOS 3.0 Architecture |
|---|---|---|
| **Frontend Framework** | Next.js 16.5.1 App Router + React 19 + Tailwind 3.4 (all `.jsx`, zero `.ts` checked) | **Keep Next.js 16 App Router + Tailwind**; introduce strict TypeScript incrementally on API contracts, hooks & new v3 components; enable `images: { unoptimized: false }` + `eslint-config-next`. |
| **Backend Services** | Split FastAPI (`inference/:8000`) + Django (`backend/:8001`) with colliding DB table names (`farmers_ai_*`) | **Consolidate Core Platform API onto FastAPI (`/api/v1/*`)**: unify ESG Accounting, Evidence Vault, Climate Copilot, and dMRV under one versioned FastAPI modular monolith (`services/api/`). Isolate Django `farmers_ai` / `national_registry_bridge` into a separate Postgres schema (`agro`, `registry`) or migrate Registry Bridge into FastAPI in Phase 8 to eliminate dual-ORM drift. |
| **Multi-Tenant Organizations & Facilities** | `esg_organization` → `esg_legal_entity` → `esg_facility` → `esg_equipment` exists in `ledger_models.py` | Preserve & extend with dated ownership transitions (merge `integration/unify-main`), hierarchical conglomerate rollups, and **Postgres Row-Level Security (RLS)** keyed on `app.current_organization_id`. |
| **RBAC & External Auditor Role** | `org_owner`, `admin`, `preparer`, `approver`, `viewer`, `auditor` roles exist across ESG/dMRV | Unify RBAC across all modules with explicit **External VVB / Assurance Auditor** role: time-bounded, read-only access to locked snapshots, calculation formulas, evidence PDFs, and inquiry threads — zero write privileges. |
| **PostgreSQL + Spatial (PostGIS)** | `docker-compose.yml` uses plain `postgres` (no PostGIS); dev defaults to SQLite | Standardize on **PostgreSQL 16 + PostGIS 3.4** (`pgvector` optional for unified dense+metadata search, reducing ChromaDB ops burden!). Store all dMRV AOI polygons and facility coordinates as native `GEOMETRY(Polygon, 4326)` with spatial GiST indexes for instant double-counting overlap queries. |
| **Object Storage & Secure Uploads** | Local disk (`inference/uploads/`) | **S3-compatible Object Storage (AWS S3 / Cloudflare R2)** with SSE-KMS encryption, tenant-scoped keys (`/{org_id}/evidence/{sha256}`), magic-byte validation, ClamAV async scan, and immutable Object Lock (WORM) once linked to a `LOCKED` reporting period. |
| **Background Processing** | FastAPI `BackgroundTasks` (in-process, lost on crash) + unused Django Celery | **Unified Redis + Celery / Dramatiq worker queue** for OCR extraction, satellite STAC/Sentinel fetching, dMRV analysis jobs, CBAM/ISO PDF report generation, and antivirus scanning with idempotent retries and dead-letter queues. |
| **API Versioning & Contracts** | Unversioned (`/api/esg/*`, `/api/carbon/*`); `APIDocs.jsx` documents fake `/api/v1/mrv/telemetry` | Prefix all endpoints `/api/v1/{esg,evidence,dmrv,copilot,registry}/*` with auto-generated OpenAPI 3.1 schema synced directly into `/company/api-docs` and typed frontend SDK (`openapi-typescript`). |
| **Calculation Reproducibility & Evidence Provenance** | Strong (`CalculationRun` + `CalculationLine` + `ReportSnapshot` + `content_sha256`) | Extend reproducibility manifest to include: `methodology_version`, `gwp_basis`, `factor_snapshot_hash`, `activity_snapshot_hash`, `extractor_version`, and `git_sha` — enabling byte-identical recalculation years later during ISO 14064 assurance. |
| **Append-Only Audit Records** | `esg_audit_event` table + dMRV SHA-256 hash chain | Enforce DB-level immutability (`REVOKE UPDATE, DELETE` + Postgres trigger) + daily anchored Merkle root export to immutable object storage. |
| **AI Tool Authorization & Model Versioning** | Read-only RAG today; synthetic dMRV meta JSON | Strict **AI Policy Layer**: every LLM/ML call passes through a tenant-scoped gateway enforcing PII masking, Redis daily token/request budgets, read-only tool allowlists, and SHA-256 model/prompt registry (`model_registry` table). |
| **Observability, Backup & DR** | Basic Python `logging`; no metrics/tracing/DR | OpenTelemetry traces + Prometheus/Grafana metrics (`latency`, `5xx`, `queue_depth`, `ocr_override_rate`), Sentry error tracking (PII scrubbed), automated Postgres WAL archiving + PITR (RPO `<= 15m`, RTO `<= 1h`), quarterly tested restore drills. |
| **Internationalization (EN + BN)** | `src/i18n.js` (3.5% coverage; 11/318 JSX files) | Namespace-split `en` / `bn` JSON catalogs (`next-intl` or `react-i18next` namespaces) with CI missing-key check, `Hind Siliguri` font tuning, BDT/USD currency formatting, and Bangla/English dual-script PDF report export. |

---

## 2. Target System Topology (CarbonOS 3.0)

```text
[ Browser / Enterprise & Mobile Field Clients ]
                      │ HTTPS (TLS 1.3, Strict CSP)
                      ▼
        [ Next.js 16 Frontend (Vercel / Edge) ]
        - Unified CarbonOS Design System (Obsidian Forest + Editorial Ivory)
        - Marketing Web + Enterprise Workspace + App Switcher (AgroCarbon)
        - Same-Origin API Proxy (/api/v1/*) + OIDC PKCE / SSO Session
                      │
                      ▼
       [ FastAPI Modular Platform API (:8000) ]  ──►  [ Redis Cluster ]
       ├── /api/v1/auth & tenancy (OIDC + RBAC)       (Rate Limits, Quotas,
       ├── /api/v1/ledger (Scope 1–3 Deterministic)    Celery Broker, Cache)
       ├── /api/v1/evidence (Bills, OCR, Vault)              │
       ├── /api/v1/compliance (CBAM, IFRS S2, ISO)           ▼
       ├── /api/v1/copilot (Evidence-Grounded RAG)   [ Async Worker Pool ]
       ├── /api/v1/atlas & dmrv (STAC, PostGIS)      (OCR, ClamAV, STAC,
       └── /api/v1/registry (Article 6 / Export)      PDF/XML Export, ML)
                      │                                      │
          ┌───────────┴──────────────┬───────────────────────┘
          ▼                          ▼
[ PostgreSQL 16 + PostGIS + RLS ]  [ S3 / R2 Object Storage (WORM) ]
 - Schema `esg` (Ledger & Audit)    - Encrypted Tenant Evidence PDFs
 - Schema `dmrv` (Spatial & Plots)  - Signed Audit Dossiers & Exports
 - Schema `agro` (Isolated Field)   - Versioned ML Artifacts (SHA-256)
 - `pgvector` (Official + Tenant    
    Multilingual RAG Embeddings)
```

---

## 3. Repository Hygiene & Packaging Reorganization (Phase 1)

1. **Decouple `akstack` from CarbonOS root:** Move `orchestrator/`, `agents/`, `phases/`, `templates/` out of `pyproject.toml` ownership (or isolate under `tools/akstack/`) and restore `pyproject.toml` `name = "carbonos"`.
2. **Quarantine/Delete Dead Code:** Remove the 11 commented-out legacy landing components, `src/assets/vite.svg`, `backend/ml_pipeline/dummy_datasets/` (100+ dummy JPGs), root prompt markdown dumps (`CarbonOS_Claude_*.md`), and `test_home.cjs` / `test_nav.cjs`.
3. **Unify `main` with `origin/integration/unify-main` & `origin/Asif`:** Reconcile Scope 3, base-year policy, migration `0012`, linked evidence auth (`d4545ac`), and honest company pages onto one clean trunk before Phase 2 starts.
