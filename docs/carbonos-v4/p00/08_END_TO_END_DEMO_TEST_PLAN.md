# 08. End-to-end demo test plan

Status of every test below: **NOT YET RUN**. They define acceptance for later phases. Results from this audit are in [11](11_VERIFICATION_EVIDENCE.md).

## 1. Environments

| Name | Purpose |
|---|---|
| E1 CI | Fixture on PostgreSQL 16, Chromium, every pull request |
| E2 Browsers | Chromium, Firefox and WebKit, nightly |
| E3 Hosted demo | The real demo address, hourly smoke test |
| E4 Presenter laptop | Network off, real projector resolution |
| E5 Real devices | Low-cost Android phone, iPhone with Safari |

Each run records the commit, fixture checksum, browser version, duration and screenshots.

## 2. Presentation flow tests

| ID | Step | Test | Pass when |
|---|---|---|---|
| D-01 | 3 | Enter the demo from a clean browser | Workspace shows a total in 5 s or less, with no error |
| D-02 | 4 | Compare the overview with the independent expected totals | Exact match at the displayed precision, in all scopes |
| D-03 | 4 | Look at the missing month | Shown as missing, not zero |
| D-04 | 5 | Upload the Bangla bill | Value, unit, period and highlighted region match the fixture |
| D-05 | 5 | Contributor tries to approve their own record | Refused with a clear reason |
| D-06 | 5 | Reviewer approves and recalculates | New total equals the expected value |
| D-07 | 5 | Open the evidence for that total | Shows bill, factor, approver and version |
| D-08 | 6 | Ask three prepared questions in each language | Every answer cites the right page |
| D-09 | 6 | Ask an unsupported question | The system declines and gives a reason |
| D-10 | 7 | Change the budget | Plan matches the stored solution in 2 s or less; ranges and label visible |
| D-11 | 7 | Export the scenario | The label "Planning scenario. Not a reported result." is in the file |
| D-12 | 8 | Open the satellite view offline | Saved image with its date; no creditable figure |
| D-13 | 9 | Open the project file | Status is "Awaiting independent verifier"; no serial shown |
| D-14 | 10 | Open the deployment page | Described as a proposal |
| D-15 | All | Reset | Fixture checksum restored in 10 s or less |

## 3. Failure tests

| ID | Failure introduced | Pass when |
|---|---|---|
| F-01 | Network off for the whole flow on E4 | Steps 1–5, 9 and 10 complete; the offline label shows |
| F-02 | API stopped during step 5 | Plain message in 2 s; no invented value; retry works |
| F-03 | API responds after 10 s | Screen stays usable; no duplicate submission |
| F-04 | 3G profile, 2% packet loss | First workspace view in 8 s or less |
| F-05 | Session expires mid-demo | Re-entry in one click, no data loss |
| F-06 | Page reload at each step | Same place, same language, same theme |
| F-07 | Copilot provider unavailable | Clear notice; no uncited answer |
| F-08 | Production build with its API down | Error state. Demo data never appears |

F-08 protects the most important rule: production must never fall back to demo data.

## 4. Integrity tests

| ID | Test | Pass when |
|---|---|---|
| I-01 | Scan every route in both languages for banned claims | None found outside an approved list |
| I-02 | Scan every number for a data class | No unlabelled figure |
| I-03 | Search network responses, page source and console for secrets | None |
| I-04 | Use tenant A's session on every tenant B record | 403 or 404 each time |
| I-05 | Change ownership after calculation, then lock | Refused (C-03) |
| I-06 | Lock with a pending Scope 3 record | Refused (C-04) |
| I-07 | Update an audit row with the application's role | Rejected by the database (C-05) |
| I-08 | Request a CBAM export | Unavailable, with a reason (C-01) |
| I-09 | Request a baseline | No creditable figure (C-02) |

## 5. Accessibility, language and visual tests

| ID | Test | Pass when |
|---|---|---|
| A-01 | axe on each demo screen, two themes, two languages, three widths | No WCAG 2.2 A or AA violation |
| A-02 | Complete the flow by keyboard only | Possible, with visible focus |
| A-03 | VoiceOver on Safari and NVDA on Firefox, steps 3–7 | A tester completes the flow unaided |
| A-04 | 200% zoom and 320 px width | No loss of content |
| A-05 | Reduced motion | No non-essential movement |
| A-06 | Bangla review | No clipped text; terms approved by a fluent reviewer |
| A-07 | Screenshot comparison at six widths | Differences approved by a reviewer |

## 6. Performance tests

| Measure | Target | Measured in P00 (local build) |
|---|---|---|
| Home LCP, mobile profile | 2.5 s | 1.66 s |
| Workspace LCP, mobile profile | 2.5 s | 3.76 s |
| Layout shift, any demo page | 0.1 | 0.381 on `/platform/saas-dashboard` |
| ESG service cold start | 5 s | 0.8–1.1 s |
| Workspace reads, 95th percentile, 20 users | 500 ms | NOT EVALUATED |

## 7. Rehearsal record

| # | Date | Commit | Fixture | Plan | Presenter | Duration | Errors | Pass |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |

Ten consecutive passes are required. An error resets the count.
