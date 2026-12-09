# 07 — Platform and Industry Storytelling

Every capability on the homepage pillars and on `/solutions` has one of three statuses (`StatusChip`): **Available**
(runs today), **Needs configuration** (works once the operator supplies credentials or approved data), **Planned**
(not built). `tests/js/marketingCopy.test.mjs` fails on any other status. Evidence for each claim:

## 1. Platform pillars (`#platform`)

| Pillar | Capability | Status | Evidence |
| :--- | :--- | :--- | :--- |
| Carbon Ledger → `/platform/esg` | Scope 1 and Scope 2 (location- and market-based) with exact decimals | Available | `inference/esg_rag/accounting.py` `calculate`; `tests/test_esg_market_based.py` |
| | Scope 3 records by category, submitted and approved separately | Available | `/scope3-records`, `…/submit|approve|reject`, `/scope3/categories` |
| | Periods that lock, snapshot and restate with a recorded reason | Available | `/periods/{id}/lock`, `/snapshots`, `/restate`, `/restatement-requests/…` |
| | Factor governance: versioned, second-person approval before use | Available | `/factors/{id}/approve`; `calculate` takes approved factors only |
| Evidence Vault → `/platform/esg` | Upload with a SHA-256 digest per document | Available | `/bills/upload`; `bill_router.py` `document_sha256` |
| | Profile-driven extraction with page and bounding box | Available | `bill_extract.py` |
| | Reviewer accept / reject per value; maker-checker activities | Available | `/bill-values/{id}/{action}`; `post_bill` refuses unconfirmed values; `/activities/{id}/approve` |
| | Questions over your documents with cited passages (advisory) | Available | `/query`; RAG Evidence AI tab |
| Climate Atlas → `/carbon-monitoring` | Sentinel-2 L2A and Sentinel-1 statistics via Copernicus Data Space | Needs configuration | `inference/carbon_monitoring/external_apis.py` (`is_configured()` requires credentials) |
| | Biomass and land-cover outputs labelled as model estimates | Available | carbon-monitoring UI labels ("SIMULATED / ILLUSTRATIVE DATA", visible in the tour screenshot) |
| | Five-part provenance | Available | `src/lib/provenance.js` |
| | Keyless basemaps | Available | commit `9074ead` (Esri basemaps, MapLibre `DmrvMapStudio`) |
| Compliance Hub → `/platform/esg` | GRI, IFRS S2, ESRS (CSRD) and TNFD templates | Available | `disclosures_catalog.py` `FRAMEWORKS` |
| | Missing data listed per requirement | Available | `MISSING_DATA`; Disclosures screen ("11 missing data") |
| | Draft, approve and publish disclosures | Available | `/periods/{id}/disclosures/{framework}/{ref}` PUT, `/approve`, `/publish` |
| | EU CBAM transitional-registry export (JSON and XML) | Available | `regulatory_exports.py`, `/periods/{id}/export/cbam` |

Printed under the pillars: CarbonOS prepares reporting; it does not certify compliance and is not endorsed by GHG
Protocol, ISO, IFRS, GRI or any regulator. Not claimed anywhere: immutable/WORM storage, antivirus scanning, formal
certification, independent verification.

## 2. Industry workflows (`/solutions`, linked from `#industries`)

| Workflow | Support item | Status | Evidence |
| :--- | :--- | :--- | :--- |
| RMG and textiles → `/platform/esg` | Bill intake, review and approval | Available | as above |
| | Scope 1 and Scope 2 calculation | Available | `accounting.py` |
| | Supplier and Scope 3 records | Available | `/scope3-records` |
| | Approved Bangladesh grid-average factor | Needs configuration | `factors/bd_grid/README.md`: derivation `BLOCKED` until source documents are provided and approved |
| | Direct buyer portal integrations | Planned | none in code |
| Manufacturing → `/platform/saas-dashboard` | Operational, financial and equity-share boundaries | Available | `accounting.inclusion_share` |
| | Refrigerant mass-balance method | Available | `accounting.MassBalance` |
| | CBAM transitional export | Available | `regulatory_exports.py` |
| | Continuous meter integrations | Planned | none in code |
| Project developers → `/carbon-monitoring` | Project onboarding and boundaries | Available | `/platform/project-onboarding` |
| | Copernicus Sentinel-1/2 statistics | Needs configuration | `external_apis.py` |
| | Provenance labels on every layer | Available | `provenance.js`, dMRV badges |
| | Registry issuance of credits | Planned | registry screens are demonstration UI |
| Agriculture → `/farmers-ai` | Farmers AI crop health (on-device model) | Available | `/farmers-ai`, `onnxruntime-web` |
| | Satellite vegetation indices | Needs configuration | `external_apis.py` |
| | Rice methane methodology notes | Available | `/sectors/rice-methane` |
| | Payments to growers | Planned | payout screens are demonstration UI |

Regulatory references: only framework names and paragraph references already in CarbonOS's own templates are used,
repeating their "references to be verified" status. No national regulation is cited, because none was re-verified
against an authoritative source in this phase.

Existing routes are preserved: `/sectors/*` (six), `/how-it-works`, `/technology`, `/company/*`.
