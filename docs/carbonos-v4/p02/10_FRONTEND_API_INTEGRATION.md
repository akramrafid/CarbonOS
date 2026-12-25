# 10. Web app and API

No page calculates emissions. Every figure comes from the service, with its unit and period. Design and layout follow the existing Climate Observatory style; the full redesign is P03.

## What people see now

| Section | New |
|---|---|
| Calculation | ± with its reason, the largest sources of error, "not known" with the missing sources, the energy balance term by term |
| Periods | Base year: version, open changes, their joint effect, who has to approve |
| Factors | Where a factor is used, what a decision would change, two-person retirement, status in words |
| Supply chain | Scope 3 by category; empty categories are named and not shown as zero; waiting and excluded records are listed |
| Report | Methodology version, base year, shares and exclusions |

The P01 notice "the ± range is too narrow" was removed, because it is no longer true.

| Screen | English | Bangla, phone |
|---|---|---|
| Calculation | [image](evidence/screens/calculation-en.jpg) | |
| Base year | [image](evidence/screens/base-year-en.jpg) | [image](evidence/screens/base-year-bn-phone.jpg) |
| Factors | [image](evidence/screens/factor-details-en.jpg) | [image](evidence/screens/factors-bn-phone.jpg) |
| Scope 3 | [image](evidence/screens/scope3-en.jpg) | [image](evidence/screens/scope3-bn-phone.jpg) |

All screens show synthetic data.

## New or changed addresses

| Address (below `/api/esg`) | Purpose |
|---|---|
| `POST /factors/{id}/approve`, `/reject`; `/retirement` and its decision | Life of a factor |
| `GET /factors/{id}/where-used`, `/impact` | Before a decision |
| `PUT /base-year-policy`; `/versions/{id}/{decision}` | Propose and decide a version. `PUT` used to change the policy at once |
| `/base-year-policy/assessment`, `/evaluate`; `/base-year-changes`; `/base-year-restatements` | Base year |
| `GET /calculations/{id}` | Also returns the sum of Scope 1 and 2 and the sum of all scopes, so that no page adds figures |
| `GET /audit-events/verify` | Also recalculates locked reports |

## Checks

| Check | Result |
|---|---|
| Five P02 journeys with two people, in Chromium | Passed |
| The same in Firefox and WebKit | See [13](13_FULL_REGRESSION_AND_CI.md) |
| All routes in English and Bangla, light and dark, axe | Passed |
| Demonstration by keyboard | Passed |
| Same texts present in both languages | Checked by a test |
| Unsupported claims | `npm run check:claims` passed |
| Accessibility score of 15 pages | 100 each |

## Limits

- **No fluent reader has checked the new Bangla texts.** The same condition is open from P01.
- The disclosure coverage panel is in English in Bangla mode. It was before P02.
- Six sections show their main text after 4.1 to 4.5 s on a slow phone, as in P01. P03 redesigns loading.
- Nobody has tested with a screen reader by hand.
