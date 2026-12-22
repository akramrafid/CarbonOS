# 05. Route-by-route UI redesign

Measurements come from [`evidence/route_metrics.csv`](evidence/route_metrics.csv), taken on 32 routes. The design system and acceptance criteria are in [04](04_PREMIUM_UI_DESIGN_DIRECTION.md).

"Small text" is the share of text elements below 12 px on desktop. "Bangla" is the share of visible text that changes when Bangla is selected. Issue IDs refer to [01](01_FULL_SYSTEM_AUDIT.md).

## 1. Route map after consolidation

There are 45 page files today. The target is 32 or fewer.

| Action | Routes |
|---|---|
| Redirect to the main copy | `/esg` → `/platform/esg`; `/carbon-registry` → `/platform/carbon-registry`; `/platform/saas` and `/demo-showcase` → `/platform/saas-dashboard`, until that page is merged; `/unauthorized` → `/forbidden` |
| Merge into the workspace | `/platform/saas-dashboard`, `/platform/verification-workflow`, `/platform/ai-detection` |
| Label as prototype, remove from main navigation | `/platform/marketplace`, `/platform/impact`, `/dashboard/farmer`, `/dashboard/farmer/earnings`, `/platform/carbon-registry` |
| Developer only, excluded from production | `/dev/design-system` |

Navigation after consolidation has five groups: **Overview, Accounting, Planning, Land and projects, Settings.**

## 2. Public pages

| Route | Measured state | Keep | Change | Phase |
|---|---|---|---|---|
| `/` | 12,456 px tall (phone 22,187); 17 font sizes; 32% small text; Bangla 93% | Globe, honest copy, data classes | Seven sections; load the globe after text; remove the "transitional CBAM export, available" claim | Claim P01; design P03 |
| `/solutions` | 19% small text; Bangla 96% | Structure | Lead with garments, metals and cement, banks | P03 |
| `/technology` | Bangla 0%; label sits beside the title | Method explanation | Diagram of the real architecture; translate | P03 |
| `/how-it-works` | Unlabelled false claims (C-06); Bangla 0% | Step layout | Rewrite around the bill-to-ledger flow; no sensors, minting or payouts | P01 |
| `/pilot` | No small text; Bangla 96% | Everything | Add what a pilot factory gives and receives | P03 |
| `/sectors/*` (6 pages) | Bangla 0% on the page measured; AWD rice, cookstoves and others have no engine | Educational content | Status line on each: available, prototype or research. Add garments, steel and cement, which are missing | Status P01; new pages P07 |
| `/company/about`, `/careers` | Bangla 0% | Copy, after a claims check | Shared template | P03 |
| `/company/trust` | 3,137 px; Bangla 0% | Limits stated openly | Capability status table generated from one data file | P03 |
| `/company/framework-docs` | Bangla 0% | Coverage disclaimer | Add GRI 102 and 103, IFRS S2 amendments, CBAM definitive regime | P07 |
| `/company/api-docs` | Code area not reachable by keyboard on phone | Structure | Generate from `openapi.yaml`; focusable code areas | P03 |
| `/company/privacy`, `/terms` | Not measured | | Legal review needed | Blocker B-10 |
| `/forbidden` | Duplicate of `/unauthorized` | | One page saying which role is needed and who can grant it | P03 |

## 3. Climate workspace: `/platform/esg`

| Section | Measured state | Keep | Change | Phase |
|---|---|---|---|---|
| Overview | 4 stacked banners and filters push figures down; first view reads "Not calculated"; Bangla 86%; mobile LCP 3.76 s | Honest empty states | Total, completeness, attention list and change since last period, all in the first view; one banner | P01 banners; P03 design |
| Ledger | 36% small text; Bangla 31% | Record drawer, approval history | Dense table with saved views, bulk submit, keyboard rows; labelled rows on phone | P03 |
| Evidence | Bangla 82% | Source region on the page image | Document and values side by side, zoom, keyboard step through fields | P04 |
| Factors | 36% small text; Bangla 41%; table not reachable by keyboard on phone | Status and approval | Version comparison, retire action, source link, where-used list | P02 |
| Periods | Not measured separately | Lock flow | Checklist before locking: pending records, ownership changes, exceptions | P02 |
| Compliance | 35% small text; one 404 error; Bangla 24% | "To be verified" labels | One matrix by framework; remove the CBAM export; gap list with owner | P01 removal; P07 |
| Metrics | Not measured separately | | Merge with Overview as "Intensity" | P03 |
| Copilot | Bangla 60% | Citations and refusal | Source panel beside the answer; clear "not enough evidence" state | P04 |
| Supply chain | 40% small text; Bangla 16% | Request list | Response status, reminders, supplier view | P07 |
| Organisation, team, audit, settings | Not measured separately | Role display | Boundary diagram with dates; audit timeline with chain check | P02 |
| `/platform/esg/callback` | Sign-in return page | | Error message with a retry | P03 |

**New: Decarbonisation Studio** at `/platform/esg?section=studio` (P06). Its menu item stays hidden until then; today it is listed as planned with no link.

## 4. Land, monitoring and projects

| Route | Measured state | Keep | Change | Phase |
|---|---|---|---|---|
| `/carbon-monitoring` | 35% small text; two levels of tabs; 8 large "Not available" cards; 2 console errors; Bangla 22% | Provenance badges, polygon tools | Map fills the page; one status line; one drawer; no creditable figure | Figure P01; design P08 |
| `/platform/mrv-dashboard` | "Real-time" wording with 0 sensors | Offline honesty | Merge into the Atlas as project monitoring | Wording P01; merge P08 |
| `/platform/project-onboarding` | Hydration error; 30% small text | Steps | One question group per step, saved drafts, eligibility result with reasons | P10 |
| `/platform/carbon-registry` | Hydration error; invented references (H-07); 21 cards; Bangla 4% | Sandbox banner | Remove invented references; show the lifecycle with "Awaiting independent verifier" | P01; P10 |
| `/platform/verification-workflow` | "Accredited auditor portal" | Role separation | Becomes the verifier's view of an evidence package | Wording P01; P10 |
| `/platform/marketplace` | 47 cards; 56% small text; hydration error; phone 12,123 px; Bangla 3% | Visual tone | Unlink. Rebuild only if a registry partner exists | P01 |
| `/platform/impact` | 4 contrast failures; large number clipped; false totals | Nothing | Replace with ledger-derived results, or remove | P01 |
| `/platform/ai-detection` | Static page; 3 contrast failures | Nothing | Remove; anomaly flags live in the ledger | P01; P05 |

## 5. SaaS dashboard: `/platform/saas-dashboard`

Measured: 34 cards, 50% small text, layout shift 0.381, three unlabelled fields, Bangla 2%, its own calculator.

Move the useful parts (client switcher, category view) into the workspace on ledger data. Fix labels and layout shift in P01, because the page may appear in a demo. Then redirect in P03.

## 6. Farmer pages

| Route | Measured state | Keep | Change | Phase |
|---|---|---|---|---|
| `/farmers-ai` | 5,143 px; 35 cards; unlabelled fields; targets too small; Bangla 12% | Camera entry | Bangla first, three large actions, 44 px targets, plain words, voice-friendly labels | Labels P01; P08 |
| `/farmers-ai/camera` | One error | Simple flow | Photo guidance; works offline and queues | P08 |
| `/farmers-ai/result` | Not measured | | "Not identified" result; refer to the 16123 agricultural call centre after confirming the number | P01 safety; P08 |
| `/harvestguard/dashboard`, `/risk-map`, `/risk-analysis/[batchId]`, `/register-batch` | Unlabelled fields; small targets; simulated weather fallback | Task focus | State "No weather data" when missing | P01; P08 |
| `/dashboard/farmer`, `/earnings` | 8 contrast failures; white text invisible in the light theme | Nothing | Unlink: no payout system exists | P01 |

## 7. Shared elements

**Dialogs and drawers.** 24 files implement one. Replace them with one `Dialog` and one `Drawer`. Each needs a title, focus trap, Escape to close, focus return, and a full-screen form on phones.

| Current file group | Decision |
|---|---|
| `components/Modal.jsx`, `ui/Drawer.jsx`, `ui/FeedbackPrimitives.jsx` | Merge into one pair |
| Activity, bill segment and ledger dialogs | Keep the task, move to the shared drawer |
| `EsgAuditModal`, `EvidenceDetailModal` | One evidence drawer; remove the assurance wording |
| `VerraSignModal`, `PurchaseConfirmModal`, `CheckoutModal`, `MrvDossierModal`, `RegistryModals` | Remove, or keep with prototype pages only |
| SaaS dialogs (5) | Replace during the merge |
| `CommandPalette`, `MobileDrawer`, `Navbar`, `TopBar` | Keep; use the shared focus code |

**Charts.** Two chart systems exist: `ClimateCharts` and custom drawings in the SaaS pages. Keep the first. Fix the scope colours, add a table view, and draw uncertainty.

**Navigation.** Labels are cut off ("Climate At…", "Decarbonizati…"). Allow two lines or a wider menu. The top bar says "Signed Out" while the page shows a signed-in demo user; use one identity source.

**Brand.** The logo says CarbonZero and the product says CarbonOS. The owner needs to choose one (B-10).

**States.** Every screen needs loading, empty, partial, error, offline, no-permission and session-expired designs. Offline is handled well in the workspace and should be the model.

## 8. Responsive behaviour

| Width | Observed | Required |
|---|---|---|
| 320 and 390 px | No overflow; pages very long; tables cramped | Labelled rows, filters in a sheet, primary action within thumb reach |
| 768 px | Covered by end-to-end tests only | Rail navigation |
| 1440 px | Main design size | Reference |
| 2560 px | Large empty margins | Permanent evidence panel in the workspace; full-width maps |

![Phone layouts](evidence/screens/06_mobile.jpg)

![2560 px layouts](evidence/screens/07_ultrawide.jpg)

## 9. Order of work

1. P01: claims, labels, contrast and language persistence on every route
2. P03: shared components, workspace shell, home, consolidation
3. P04–P08: each engine's screens with that engine

A redesigned screen never ships ahead of the engine it presents.
