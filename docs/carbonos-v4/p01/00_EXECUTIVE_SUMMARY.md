# 00. Executive summary

CarbonOS 4.0, phase P01: truth, safety and a demonstration that works.

## Verdict: **BLOCKED**

The engineering work is finished and tested. The phase cannot be accepted yet, because it needs actions that only the owner or other people can take.

**The most urgent one: old OpenWeather and Blynk keys are still in the public history of the repository. Replace them now.**

| Question | Answer |
|---|---|
| Is anything false still shown to visitors? | None known. An automatic check runs on every change |
| Can a locked report be wrong in the ways P00 found? | No |
| Can one customer see another's records? | No. Every route that takes a record was tried |
| Does the demonstration work without internet? | Yes, on a laptop. Ten rehearsals in a row passed, five of them without a network |
| Can visitors open it on the web? | Not yet. Hosting needs the owner's approval |
| Is CarbonOS ready for paying customers? | **No**, and this phase does not say so |

## What the owner needs to do

| # | Action | Who | Steps |
|---|---|---|---|
| 1 | Replace the exposed OpenWeather and Blynk keys | Holder of the accounts | [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) |
| 2 | Protect the `main` branch | Repository administrator | [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) |
| 3 | Approve cost and address for the hosted demonstration | Owner | [07](07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md) |
| 4 | Have a fluent reader check the Bangla | A reviewer | [08](08_FRONTEND_AND_ACCESSIBILITY_REPORT.md) |
| 5 | Have a second person calculate the four expected totals | Anyone with a spreadsheet | [06](06_DEMO_DATA_AND_NUMERICAL_VERIFICATION.md) |

After 1, 2, 4 and 5 the verdict becomes CONDITIONAL PASS. With 3 as well, it becomes PASS.

## What changed

| Before | Now |
|---|---|
| Pages showed invented credits, approvals, farmer payouts and live sensors | Removed or rewritten. 13 prototype pages were taken down |
| The CBAM export and the forest credit figure were wrong | Withdrawn. The service says why |
| A period could be locked with outdated or unreviewed figures | Refused |
| The application could change its own audit trail | The database refuses it, and a chain of checksums shows tampering |
| Farm records were visible to other users | Private to their owner |
| Known vulnerabilities in Python packages | Updated. One without a fix is listed; the affected function is not used |
| The demonstration needed a service that was down | One command starts it on a laptop, without internet |
| The language went back to English on each reload | Kept, in English and Bangla |

## The demonstration

A fictional factory group, Shapla Textiles, adds a Bangla electricity bill. The presenter checks the values, tries to approve their own record and is refused. A second person approves, and the total rises by exactly 158,400 kWh × 0.64 = 101,376 kg CO2e. The report then leads back from the total to the bill.

A separate calculation, which shares no code with CarbonOS, gives the same totals.

## Known limits

- The ± ranges on screen are too narrow. The screens say so. P02 corrects them.
- Six workspace sections are slow on a slow phone: 4.2 to 4.4 s against a target of 2.5 s.
- The biomass model was trained on synthetic data and has not been checked in the field.
- All tests were automated and written by the author of the changes. No outside party has reviewed the method, the figures or the security.

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_BRANCH_RECONCILIATION.md) Baseline and branches | [08](08_FRONTEND_AND_ACCESSIBILITY_REPORT.md) Front end and accessibility |
| [02](02_CLAIMS_AND_SCIENTIFIC_REMEDIATION.md) Claims and science | [09](09_DEMO_REHEARSAL_RECORD.md) Rehearsal record |
| [03](03_LEDGER_INTEGRITY_REPORT.md) Ledger | [10](10_PERFORMANCE_REPORT.md) Performance |
| [04](04_SECURITY_AND_TENANT_ISOLATION.md) Security | [11](11_REGRESSION_AND_CI_EVIDENCE.md) Tests and CI |
| [05](05_DEPENDENCY_AND_SECRET_REMEDIATION.md) Packages and keys | [12](12_P01_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [06](06_DEMO_DATA_AND_NUMERICAL_VERIFICATION.md) Data and numbers | [13](13_PHASE_P02_HANDOFF.md) Hand-over to P02 |
| [07](07_OFFLINE_AND_HOSTED_DEMO_ARCHITECTURE.md) Offline and hosted demonstration | |
