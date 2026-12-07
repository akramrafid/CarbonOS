# Product Measurement Plan

## North-Star Outcome

- **North-star metric:** Weekly completed dual-control verified carbon ledger snapshots (`period_locked`) and completed dMRV parcel audits.
- **Activation definition:** Organization uploads or loads its first utility bill / parcel boundary and reaches a calculated emissions estimate (`estimate_generated`) within the initial workspace session.
- **Revenue event:** Enterprise or Institutional node provisioning request submitted from `/platform/saas-dashboard` or `/#pricing` (pilot licensing currently in demo/pilot stage).
- **Retention window:** 30-day recurring reporting period locks and monthly utility bill intake continuity.
- **Guardrails:** Dual-control integrity (`approved_by != created_by`), zero unflagged synthetic factor leaks to non-demo tenants, Lighthouse/CWV responsiveness, and < 1% UI runtime error rate.

## Funnel

| Stage | User intent | Event | Owner | Primary metric | Guardrail |
|---|---|---|---|---|---|
| Acquisition | Explore Bangladesh MRV & ESG platform on landing page | `landing_cta_clicked` | `growth-cro-engineer` | CTA click-through rate | Honest demo/pilot labels visible |
| Signup start | Open workspace onboarding or invitation accept flow | `auth_flow_started` | `product-analytics-engineer` | Onboarding start rate | Minimal fields, consent honored |
| Signup complete | Authenticate session / accept approver invite | `workspace_session_active` | `product-analytics-engineer` | Authenticated workspace entry rate | Strict tenant isolation enforced |
| Activation | Upload utility bill PDF or run sample bill extraction | `esg_bill_uploaded` | `senior-frontend-engineer` | % new sessions completing extraction | `calc_blockers` displayed clearly |
| Core value | Resolve gaps & run dual-control period lock or VVB audit | `esg_period_locked` | `senior-backend-engineer` | Dual-approved reporting periods | Two distinct principals required |
| Checkout start | Select Starter / Institutional / Sovereign tier CTA | `pricing_tier_selected` | `growth-cro-engineer` | Node inquiry conversion rate | Transparent BDT pricing & status |
| Paid conversion | Formalize enterprise pilot or node agreement | `pilot_contract_activated` | `coordinator` | Active pilot / paid organizations | Offline contract confirmation |
| Retention | Monthly recurring bill uploads & Sentinel-2 epoch audits | `monthly_reporting_cycle` | `senior-pm` | 30-day active workspace retention | Data retention & hard-delete honoring |

## Event Contract

Every event below must list trigger, actor, schema version, destination, non-sensitive properties, retention, consent behavior, deduplication key, and the product decision it supports. *(Note: Product telemetry SDK integration is currently client-local; external analytics sink is Pending — not yet connected in pilot build.)*

| Event name | Trigger | Properties | Consent | Decision supported |
|---|---|---|---|---|
| `landing_cta_clicked` | Primary hero or pricing CTA clicked (`/` route) | `schema_v: 1`, `target_route`, `section_id`, `theme` | analytics (opt-in) | Measure hero/pricing messaging clarity |
| `esg_bill_uploaded` | Utility bill uploaded in `BillIntakeWizard` or Extractor | `schema_v: 1`, `file_ext`, `profile_matched`, `is_demo` | functional/analytics | Identify unsupported utility bill formats |
| `esg_estimate_generated` | Indicative or approved emissions calculated | `schema_v: 1`, `blocker_count`, `has_provisional_factor` | functional | Track self-serve blocker resolution friction |
| `esg_period_locked` | Approver locks a reporting period ledger snapshot | `schema_v: 1`, `period_scope_count` | audit_log (server) | Measure core dual-control verification throughput |
| `dmrv_layer_switched` | Auditor switches satellite index layer on `/carbon-monitoring` | `schema_v: 1`, `layer_id`, `basemap` | analytics (opt-in) | Prioritize EO index pipelines (NDVI vs EVI vs NDWI) |

Never send raw email, phone, message body, auth token, precise location coordinates, extracted utility bill text, or sensitive categories unless a documented privacy decision explicitly permits it.

## Attribution

- Allowed campaign parameters: `utm_source`, `utm_medium`, `utm_campaign` (sanitized ASCII, max 64 chars).
- Persistence window: Session-scoped `sessionStorage` only; cleared on session end.
- PII policy: Zero PII attached to analytics events; internal user identity uses opaque SHA-256 / UUID `sub` on server audit logs only.
- Server/client reconciliation: Server-side `esg_audit_event` ledger commits (`period_locked`, `activity_approved`) serve as source of truth for core activation metrics.

## Experiment Registry

| Experiment | Hypothesis | Audience | Variants | Primary metric | Guardrails | Stop/rollback |
|---|---|---|---|---|---|---|
| `EXP-2026-01` *(Proposed — not running)* | Guided 5-step bill intake wizard increases first-bill completion vs. raw table upload | First-time ESG workspace sessions | `control` (table extractor), `treatment` (stepped wizard) | `esg_estimate_generated` completion rate | Validation error rate <= control; `0` WCAG AA regressions | Revert route default in `EsgWorkspace.jsx` |

No experiment ships without a pre-registered metric, exposure event, eligibility rule, minimum sample/duration rule, and rollback owner.

## Quality Checks

- [x] Consent is respected and zero external tracking beacons fire without opt-in (external analytics sink Pending in pilot build).
- [x] Server-side ledger mutations deduplicate via `idempotency_key` and SHA-256 checksums.
- [ ] Live production funnel telemetry ingestion verified post-deployment (`Pending — pilot deployment`).
- [ ] Exposure event instrumentation wired for `EXP-2026-01` before launch.
- [x] Event catalog avoids raw PII, tokens, and document contents by design.
