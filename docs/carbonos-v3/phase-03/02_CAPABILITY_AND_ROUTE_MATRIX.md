# 02 — Capability and Route Matrix

Status labels come from `src/config/nav.config.js`; the dashboard layout shows a notice on every page whose item is
not `available` (`f0f7924`, enforced by `tests/js/workspaceShell.test.mjs`, which walks every dashboard page).
"Backed by" names the API that supplies real data; a module without one is never shown as live.

## Workspace sections (`/platform/esg?section=…`, `src/config/workspaceSections.js`)

| Section | Route | Status | Backed by | Phase 03 change |
| :--- | :--- | :--- | :--- | :--- |
| Command Center | `/platform/esg` | available | `/api/esg/periods/*/calculations`, activities, factors | New (`1906953`) |
| Carbon Ledger | `?section=ledger` | available | `/api/esg/activities`, calculations, audit events | Record drawer, lineage (`96dec65`) |
| Evidence Vault | `?section=evidence` | available | `/api/esg/bills/*` review endpoints | Split-pane review (`d8ebd0f`) |
| Emission Factors | `?section=factors` | available | `/api/esg/factors` (dual control) | Governance view (`54fe16a`) |
| Reporting Periods | `?section=periods` | available | `/api/esg/periods/*` (lock, restate) | Navigation only |
| Compliance Hub | `?section=compliance` | available | disclosures, snapshots, gap report | Five-step ladder (`402a375`) |
| Metrics | `?section=metrics` | available | `/api/esg/metrics` | Navigation only |
| Climate Copilot | `?section=copilot` | available (read-only) | RAG `/api/esg/query` | Framing and scope (`5205359`) |
| Supply chain (Scope 3) | `?section=supply-chain` | available | `/api/esg/scope3-records` | Navigation only |
| Organization | `?section=organization` | available | organizations, facilities, periods | — |
| Team | `?section=team` | requires `admin` | members, invitations | — |
| Audit | `?section=audit` | requires `review` | `/api/esg/audit-events` | — |
| Settings | `?section=settings` | available | role permissions (client), language, theme | New (`1906953`) |

## Geospatial and other application routes

| Item | Route | Status | Notes |
| :--- | :--- | :--- | :--- |
| Climate Atlas | `/carbon-monitoring` | needs setup | Server analysis needs `NEXT_PUBLIC_FASTAPI_API_URL`; without it the page says so (doc 11) |
| Digital MRV | `/platform/mrv-dashboard` | experimental | Outputs are not measurements |
| Carbon Registry | `/platform/carbon-registry` | sandbox | No external registry connection |
| Offtake marketplace | `/platform/marketplace` | sandbox | No payment, no retirement (`be52dd8`) |
| Demo dashboard, Verification workflow, AI change detection, Project onboarding, SDG impact | `/platform/*` | demo | Illustrative data only |
| Decarbonization Studio | — | planned | Listed, not a link |
| Field & Agriculture app (Crop Health AI, Field Camera, HarvestGuard, Batch Registration, Risk Map, MFS Payouts) | `/farmers-ai*`, `/harvestguard/*`, `/dashboard/farmer/earnings` | experimental / demo | Behind the app switcher |

## Public routes

`/`, `/solutions`, `/pilot`, `/how-it-works`, `/technology`, `/company/*`. `/editorial.html` → temporary redirect to
`/` (doc 15).

## Supported vs planned (no capability claimed without an API)

| Capability | State |
| :--- | :--- |
| Cross-record global search | Not implemented; the command palette says so and offers navigation and real actions only |
| Organisation profile editing, facility edit/delete | Not implemented (create and list only); no button pretends otherwise |
| Malware scanning, immutable evidence storage | Not implemented; nothing claims them (external blockers, doc 18) |
| Independent verification, regulatory compliance | Outside CarbonOS; never inferred (doc 09) |
| Server satellite analysis | Implemented; result labelled by its declared data source (doc 11) |
