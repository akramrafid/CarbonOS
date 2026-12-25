# 10. Scientific and security risk register

Likelihood and impact are the auditors' judgement: L low, M medium, H high. "Now" describes the current code. Issue IDs refer to [01](01_FULL_SYSTEM_AUDIT.md) and blockers to [09](09_FULL_IMPLEMENTATION_ROADMAP.md).

## 1. Scientific and claims risks

| ID | Risk | Now | Likelihood | Impact | Control | Phase |
|---|---|---|---|---|---|---|
| S-01 | Standing forest carbon presented as creditable | C-02 | H | H | Return no creditable figure until a valid baseline exists | P01, P08 |
| S-02 | Simulated baseline read as real | H-08 | H | H | Required data class in every record and response | P01 |
| S-03 | CBAM declaration for goods outside the scheme | C-01 | M | H | Withdraw, then rebuild with a code check | P01, P07 |
| S-04 | Uncertainty reported too low | H-02 | H | M | Correlated propagation, tested against worked examples | P02 |
| S-05 | An unofficial grid factor used in a real report | Placeholder in demo; the real ledger refuses defaults | M | H | Keep the refusal; approval by two people | B-05 |
| S-06 | Synthetic training described as validation | M-09 | H | H | Relabel; validate on field plots | P01, P08 |
| S-07 | Wrong crop advice harms a farmer | H-10 | M | H | "Not identified", agronomist-approved advice only | P01, P08 |
| S-08 | Forecast shown as fact | No engine yet | M | M | Interval always visible; decline when data is short | P05 |
| S-09 | Planned savings reported as achieved | No engine yet | M | H | Scenario values cannot enter the ledger | P06 |
| S-10 | False claim of issuance or official approval | C-06, H-07 | H | H | Remove; automated phrase check; owner sign-off | P01 |
| S-11 | Copilot gives an unsupported answer | Refusal rate 0.275 on `main`, per the 04B recovery report | M | H | 04B recovery decision; blind test | P04 |
| S-12 | A standard changes and the template does not | GRI 102/103, IFRS S2, CBAM | H | M | Version date on each framework; review each quarter | P07 |
| S-13 | Benchmarks written by the authors look better than reality | nDCG@5 of 0.94 | H | M | Say "internal test"; independent test set | P04 |
| S-14 | The same tonne counted twice across buyers or projects | No check | M | H | Location, period and registry-reference checks | P10 |

## 2. Security and privacy risks

| ID | Threat | Now | Likelihood | Impact | Control | Phase |
|---|---|---|---|---|---|---|
| T-01 | Exposed credentials are used | C-08 | H | M | Rotate, redact, scan in CI | P01 |
| T-02 | One tenant reads another's data | C-07; ESG routes pass their tests | M | H | Owner filters, cross-tenant tests, row-level security | P01, P02 |
| T-03 | Insider alters the audit trail | C-05 | M | H | Triggers, hash chain, separate roles | P01, P11 |
| T-04 | One person changes a locked report | H-04 | M | H | Two-person default | P01 |
| T-05 | Forged role claim | H-12 | M | H | One identity system with membership check | P01, P11 |
| T-06 | Denial of service through uploads | H-01 | H | M | Upgrade, size limits, worker isolation | P01 |
| T-07 | Strangers use our satellite quota | H-13 | M | M | Session and rate limit | P01 |
| T-08 | Malicious document attacks the parser | No malware scan | M | H | Isolated worker, scanning | P11 |
| T-09 | Instructions hidden in a document steer the copilot | Read-only tools limit damage | M | M | Treat documents as data; attack tests | P04 |
| T-10 | Token stolen from the browser | sessionStorage, inline scripts allowed | L | H | HTTP-only cookie, strict CSP | P03, P11 |
| T-11 | Unreviewed push reaches production | H-14 | M | H | Branch protection | P01 |
| T-12 | Data loss | No restore drill on record | M | H | Point-in-time recovery, quarterly drill | P11 |
| T-13 | Farmer location or personal data exposed | C-07; coordinates stored | M | H | Data minimisation, coarse location by default, retention rules | P08 |
| T-14 | Production shows demo data during an outage | Workspace showed an honest offline state in our check | L | H | Separate deployments; test F-08 | P01 |
| T-15 | Supply-chain attack in a dependency | npm lockfile exists; Python versions partly open | M | H | Locked Python versions, audits in CI | P01 |

## 3. Presentation risks

| ID | Risk | Control |
|---|---|---|
| R-01 | Backend unavailable | Plan B on the laptop |
| R-02 | A policy fact is out of date | Recheck in the same week |
| R-03 | Audience hears "certified" or "approved" | Fixed wording, rehearsed answers |
| R-04 | Someone opens a page outside the script | P01 covers every public route |
| R-05 | Bangla text wrong or clipped | Fluent review on the actual screen size |

## 4. Rules for every phase

1. AI does not write emissions figures.
2. No approved factor means no result, with the reason shown.
3. Simulated data is labelled in storage, API, screen and export.
4. No status of issued, verified or certified without a document from the body that granted it.
5. Production never falls back to demonstration data.
6. Every tenant-owned record is filtered by tenant, and a test proves it.
7. Heavy model training never runs on a laptop.
