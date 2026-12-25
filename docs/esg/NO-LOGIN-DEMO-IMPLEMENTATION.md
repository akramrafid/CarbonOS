# CarbonOS ESG SaaS — No-Login Ephemeral Demo Mode Architecture

> Written before P01. The dataset, the four people and the session renewal are described in `docs/carbonos-v4/p01/07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md`, which applies where the two differ.

## 1. Executive Summary & Design Rationale

Per owner decision and architectural specification, CarbonOS ESG SaaS delivers **immediate, zero-friction access to the full ESG workspace (`/platform/esg`) without requiring user registration, login, or external identity provider setup (Auth0, Supabase, Keycloak, etc.)**.

Crucially, **no-login direct access does NOT mean disabling authentication or tenant isolation on the backend**. Bypassing authorization or using a single shared global tenant would violate fundamental SaaS security and allow cross-visitor data tampering.

Instead, CarbonOS implements an **Isolated Ephemeral Demo Mode (`ESG_ACCESS_MODE=isolated_demo`)**:
1. When a visitor navigates to `/platform/esg`, the browser requests an ephemeral demo session (`POST /api/esg/demo/session`).
2. The backend generates an unguessable subject ID (`demo-<uuid>`), creates an isolated demo tenant (`ESGOrganization(is_demo=True)`), seeds realistic sample facilities, periods, and cited emission factors, and issues a cryptographically signed, short-lived JWT.
3. All subsequent API calls require this Bearer token. Tenant identity is resolved strictly on the server from `ESGMembership` records—client input is never trusted for tenant identity or role.
4. Separation-of-duties (dual-control) approval workflows are fully exercisable in demo mode via a simulated **Reviewer Persona**, maintaining 100% genuine backend verification without fake assurances.
5. All demo screens, calculations, and exports visibly display `DEMO WORKSPACE — SAMPLE DATA / NOT ASSURED`.

---

## 2. Operating Access Modes (`ESG_ACCESS_MODE`)

| Mode | Allowed Environments | Behavior | Security Guarantees |
| :--- | :--- | :--- | :--- |
| `protected` | Production, Staging | Default in production. Refuses demo session creation (403). Requires validated OIDC identity provider (`ESG_AUTH_JWKS_URL`). | Deny by default. Fail closed if unconfigured. No demo endpoints. |
| `isolated_demo` / `demo` | Development, Demo, Preview | Auto-provisions isolated, ephemeral demo tenant. Generates signed demo JWT. Seeds synthetic Bangladesh benchmark data. | Full tenant isolation. Rate-limited by IP. Global factor corpora write-protected. |
| `local_dev` | Local loopback | Operates identically to `isolated_demo` for local testing. | Restricted to loopback / local development. |

---

## 3. Endpoints Specification

### `POST /api/esg/demo/session`
- **Authentication:** None (Public bootstrap endpoint).
- **Rate Limit:** Rate-limited by client IP (`10` requests / `60s` per IP by default, configurable via `ESG_DEMO_SESSION_RATE_LIMIT`, returning `429` with `Retry-After: 60`).
- **Access Guard:** Available only when `ESG_ACCESS_MODE in ("isolated_demo", "demo", "local_dev")`. Returns 403 Forbidden in `protected` mode.
- **Workflow:**
  1. Mint unguessable subject identifier: `sub = "demo-" + uuid.uuid4().hex[:12]`.
  2. Create demo tenant: `ESGOrganization(name="Demo Enterprise [SAMPLE DATA]", is_demo=True, created_by_sub=sub)`.
  3. Create owner membership: `ESGMembership(organization_id=org.id, user_sub=sub, role="org_owner")`.
  4. Create reviewer membership: `ESGMembership(organization_id=org.id, user_sub=f"{sub}-reviewer", role="auditor")`.
  5. Seed synthetic domain records:
     - Legal Entity: "Dhaka Apparel Mills Ltd [SAMPLE DATA]" (Country: BD, Operational Control).
     - Facility: "Savar Spinning Unit 1 [SAMPLE DATA]" (Grid Region: BD-NATIONAL-GRID).
     - Reporting Period: "FY2024-25 [SAMPLE DATA]" (2024-07-01 to 2025-06-30, status: OPEN).
     - Approved Emission Factors:
       - Bangladesh National Grid Electricity (2023) [0.640 kgCO2e/kWh, Scope 2 location, source: Dept of Environment BD / IEA].
       - Stationary Diesel Combustion [2.68 kgCO2e/liter, Scope 1 direct, source: IPCC 2006].
       - Natural Gas Boiler [2.02 kgCO2e/m3, Scope 1 direct, source: IPCC 2006].
     - Sample Activities:
       - Electricity Grid: 125,000 kWh (Status: APPROVED, pre-approved for calculation demonstration).
       - Diesel Generator: 4,500 L (Status: SUBMITTED, ready for second-person review demonstration).
     - Sample Metric Observations: Water consumption, female workforce %, board climate oversight.
  6. Mint signed JWTs (HS256) valid for 2 hours for both `sub` and `sub-reviewer`.
- **Response:**
  ```json
  {
    "token": "<jwt-token-for-owner>",
    "reviewer_token": "<jwt-token-for-reviewer>",
    "organization_id": "<uuid>",
    "organization_name": "Demo Enterprise [SAMPLE DATA]",
    "role": "org_owner",
    "reviewer_role": "auditor",
    "is_demo": true,
    "expires_at": "2026-10-25T17:15:00Z"
  }
  ```

### `POST /api/esg/demo/reset`
- **Authentication:** Bearer token (Requires `admin` permission on the tenant).
- **Access Guard:** Permitted only when `principal.is_demo is True`. Returns 403 Forbidden for non-demo organizations.
- **Workflow:** Deletes existing demo organization and cascading records, generates a clean re-seeded demo organization, and returns updated session credentials.

---

## 4. Segregation of Duties (Dual-Control) in Demo Mode

The GHG Protocol and enterprise ESG standards strictly mandate **separation of duties**: the submitter of an activity record cannot approve their own record (`rec.reviewed_by <> rec.created_by`).

In demo mode, rather than weakening or bypassing this check:
- The backend creates two subjects for the demo workspace: `sub` (Owner/Submitter) and `sub-reviewer` (Auditor/Reviewer).
- The UI provides a **Persona Switcher** (`Submitter Persona` vs `Simulate Reviewer Persona`).
- Submitting an activity or metric uses the primary token (`sub`).
- Approving the activity uses the reviewer token (`sub-reviewer`).
- The database check constraint `reviewed_by <> created_by` passes legitimately.
- The UI displays an explicit badge: `SIMULATED REVIEWER PERSONA — FOR DEMO TESTING ONLY`.

---

## 5. Threat Mitigations & Safety Boundaries

1. **Cross-Tenant Isolation:** Visitor A cannot view or mutate Visitor B's demo workspace. `ESGMembership` lookup inside `get_principal()` completely scopes all queries to `principal.organization_id`.
2. **Corpora Write Protection:** Demo principals are forbidden from uploading to global corpora (`global_regulatory`, `global_ef`).
3. **No Fake Accreditations:** All sample figures, factors, and calculations are stamped `DEMO / SAMPLE DATA / NOT ASSURED`.
4. **Guarded LLM Usage:** External Gemini RAG calls remain active in demo mode subject to a UTC daily call cap (`ESG_DEMO_LLM_DAILY_CAP`, default `50`) and kill-switch (`ESG_DEMO_LLM_ENABLED`, default `true`), falling back cleanly to deterministic `retrieval-only` excerpts when exhausted; external LLM bill extraction (`ESG_LLM_EXTRACTION_ENABLED`) remains disabled unless explicitly enabled alongside signed processing terms (`ESG_LLM_PROCESSING_TERMS_REF`).
5. **Upload Safeguards & Quota:** Demo workspaces enforce `ESG_DEMO_UPLOADS_ENABLED` (default `true`), `ESG_DEMO_MAX_UPLOAD_BYTES` (default `5 MB` per file), and `ESG_DEMO_MAX_UPLOADS_PER_ORG` (default `5` tenant docs + bills combined), displaying a sandbox warning against uploading confidential/personal documents.
6. **Session Expiry & Storage:** Demo tokens expire after 2 hours and are stored in `sessionStorage` only (cleared on tab close or `Sign out`); HTTP `401`/`403`/`429`/`503` responses surface explicit recovery/error states without silent mock fallback when a backend is configured.

---

## 6. Endpoint Classification Matrix

| Route Group | Classification | Behavior in `isolated_demo` |
| :--- | :--- | :--- |
| `GET /api/esg/health`, `GET /api/esg/demo/status` | `DEMO_ALLOWED` (public) | Read-only mode/health metadata |
| `POST /api/esg/demo/session` | `DEMO_ALLOWED` (public, IP-limited) | Provisions isolated `is_demo=True` org + 2h JWTs |
| `POST /api/esg/demo/reset` | `DEMO_ALLOWED` (`is_demo` only) | Cleans and re-seeds the caller's demo org (403 on real orgs) |
| `/api/esg/sample-footprint`, `/api/esg/entity-tree` | `DEMO_ALLOWED` (`is_demo` only) | Returns labeled `DEMO_SAMPLE` benchmark payloads (404 on real orgs) |
| `/api/esg/me`, `/api/esg/organizations` (GET), `/api/esg/facilities*`, `/api/esg/periods*`, `/api/esg/factors*`, `/api/esg/activities*`, `/api/esg/metrics*`, `/api/esg/disclosures*`, `/api/esg/snapshots/*/export`, `/api/esg/audit-trail` | `DEMO_ALLOWED` (tenant-scoped) | Scoped to caller's isolated demo org via JWT `sub` -> `ESGMembership`; snapshots/exports stamped `DEMO WORKSPACE — SAMPLE DATA / NOT VERIFIED / NOT FOR REPORTING` |
| `/api/esg/bills*`, `/api/esg/ingest`, `/api/esg/extract-footprint` | `DEMO_ALLOWED` (quota-capped) | Enforces `ESG_DEMO_UPLOADS_ENABLED`, 5 MB file cap, and 5-file per-org cap |
| `/api/esg/query` | `DEMO_ALLOWED` (budget-capped) | Uses Gemini up to `ESG_DEMO_LLM_DAILY_CAP`, then falls back to `retrieval-only` |
| `POST /api/esg/ingest` (`corpus=regulatory\|emission_factors`), global factor admin writes | `PROTECTED_ONLY` | Denied (`403`) unless caller is a configured `ESG_PLATFORM_OPERATOR_SUBS` |
| `POST /api/esg/organizations` | `PROTECTED_ONLY` | Denied (`403`) for `identity.is_demo` |
| Supplier portal remote unauthenticated submission | `DISABLED` | `supplier_collaborator` holds empty permission set (`403`) |

---

## 7. Token Storage & XSS Tradeoffs

- Demo and OIDC SPA sessions use Bearer tokens stored in browser `sessionStorage` rather than `localStorage` and are never passed in URLs.
- **Why Bearer in `sessionStorage` for this phase:** Cross-origin deployments (e.g., static Vercel frontend calling a Render FastAPI origin) avoid third-party cookie restrictions and CSRF surface on state-changing requests, while `sessionStorage` bounds exposure to the open browser tab and the short 2-hour token lifetime.
- **Production tradeoff:** Any XSS vulnerability on the frontend origin could read `sessionStorage`. When deploying multi-user production authentication, move session cookies to `HttpOnly; Secure; SameSite=Lax` (or a same-origin BFF proxy) alongside CSP hardening.

---

## 8. Future Auth Upgrade & Demo-to-Real Migration Contract

- **Provider independence:** Backend accounting, ledger, and bill-intake services depend exclusively on `Principal` (`sub`, `organization_id`, `role`, `is_demo`, `is_platform_operator`, `verified_email`) resolved via `ESGMembership` — never on Auth0/Supabase/Keycloak-specific user schemas.
- **No silent promotion:** Real production organizations (`is_demo=False`) are unreachable by `demo-*` subjects. An ephemeral demo workspace is never automatically promoted to a real customer organization; any future migration feature must require authenticated ownership verification, explicit user consent, and an audited migration flow.

---

## 9. Deferred Pre-Public-Launch Blockers

The following items from the security/demo readiness review remain intentionally deferred for local/controlled use and **must be completed before opening a wide public URL**:
1. **Scheduled Demo TTL Cleanup & Active Workspace Cap (Prompt Phase B.1 / Req. Test #12):** Background reaper deleting expired `is_demo=True` SQL rows, on-disk `uploads/<org_id>`, and Chroma vectors after TTL, plus global cap (`ESG_MAX_ACTIVE_DEMO_ORGS`) and strict `local_dev` loopback verification.
2. **Legacy `/platform/saas` Attestation & `AI score` Copy Cleanup (Prompt Phase D):** Removal/replacement of remaining legacy attestation copy and default `9.3 AI score` gauge strings in unused/legacy `/platform/saas` views.
