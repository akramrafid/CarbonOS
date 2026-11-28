# CarbonOS Funnel & Conversion Principles

## North-Star Activation Outcome

- **North-Star Outcome:** A verified, dual-control carbon inventory calculation snapshot or verified dMRV dossier generated from uploaded primary evidence (utility bills, satellite AOI polygons, or field logs).
- **Target Personas:** Bangladeshi RMG/textile ESG officers (utility intake & CSRD/GHG Protocol compliance), Institutional VVB auditors (VM0047/VM0048 dMRV), and Agritech extension coordinators (HarvestGuard / smallholder payout rails).

## Lifecycle Funnel

| Stage | User Intent | Primary Route | Activation Signal | Truthfulness Guardrail |
|---|---|---|---|---|
| **1. Acquisition** | Evaluate Bangladesh dMRV, ESG SaaS, and Registry capabilities | `/` | Hero CTA or primary module navigation clicked | Demo / pilot telemetry clearly labeled; zero unverified sovereign endorsement claims |
| **2. Exploration** | Inspect Verra VM0047 dMRV, Enterprise ESG, or Registry workflows | `/technology`, `/carbon-monitoring`, `/platform/carbon-registry` | Interactive station/layer or compliance tab explored | Synthetic / unverified models explicitly labeled (`model, unverified` / `DEMO DATA`) |
| **3. First Value (Intake)** | Upload utility bill PDF/image or load facility template | `/platform/esg` (`BillIntakeWizard`), `/platform/saas-dashboard` | `bill_uploaded` and extracted line items rendered | Uncertainty, OCR gaps, and missing factors block ledger posting (`calc_blockers`) |
| **4. Gap Resolution** | Confirm extracted quantities, dates, and gas heating certificates | `/platform/esg` | `bill_gaps_resolved` and indicative estimate calculated | Indicative estimates carry mandatory non-audit disclaimer |
| **5. Core Value (Dual-Control)** | Invite second approver and lock reporting period | `/platform/esg`, `/platform/carbon-registry` | `period_locked` with immutable SHA-256 snapshot | Creator cannot self-approve (`approved_by != created_by`) |
| **6. Retention / Field Sync** | Ongoing crop monitoring, IoT station streaming, and registry settlement | `/farmers-ai`, `/platform/impact`, `/platform/mrv-dashboard` | Repeat diagnostic scan or ledger period lock | 97% direct participant payout share model transparently itemized |

## Ethical CRO Guardrails

1. **No Fake Urgency or Scarcity:** Never display artificial countdowns, fabricated buyer counters, or synthetic waitlist pressure.
2. **Truthful Environment Labeling:** Demo / sandbox pricing tiers, simulated market spot prices, and provisional emission factors (`DRAFT`) must always state their non-audited status.
3. **One Primary CTA Per View:** Each surface exposes one unmistakable primary action (`variant="primary"`), preventing choice overload.
4. **Consent Before Telemetry:** Analytics events must respect user opt-out and never capture bill document contents, JWTs, or raw PII.
