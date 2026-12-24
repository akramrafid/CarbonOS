# 17. P06 acceptance report

## Verdict: **CONDITIONAL PASS**

The software is built and tested. The choice of measures is exact within its model and was confirmed by a second program. There are no data of a real facility, no offers, no approved grid factor and no outside engineering review. **For a real investment the state is BLOCKED.**

| Gate | Result | Why |
|---|---|---|
| Engineering | **Pass** | All suites, see [16](16_FULL_REGRESSION_AND_CI.md) |
| Mathematics | **Pass, internal** | 2,100 random plans and 141,740 pairs without a difference; 14 of 14 planted errors noticed ([06](06_INDEPENDENT_OPTIMIZER_VERIFICATION.md)). Second program, not second person |
| Engineering content | **Conditional** | Mechanisms have sources. Nobody outside has reviewed the library or the model |
| Product | **Conditional** | Both languages, keyboard and phone tested. No fluent Bangla reader, no real screen reader, no independent design approval |
| Security | **Pass in the tests** | No leak between organizations, no write to the ledger, no outside service. No outside penetration test |
| Real investment | **BLOCKED** | No survey, no offers, no tariffs, no approved factor, no engineer |

**Earlier phases:**

| Phase | Verdict | P06 changes it? |
|---|---|---|
| P01 | **BLOCKED** | No. The exposed OpenWeather and Blynk keys count as compromised until they are replaced and the old ones are confirmed dead |
| P02 to P05 | **CONDITIONAL PASS** | No |

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Nothing was merged or deployed.** Only the owner can give the final acceptance.

## The specification, point by point

| Requirement | State | Evidence |
|---|---|---|
| Governed library, sources, no invented values | Met. 20 measures can be calculated, 3 are only described | [02](02_MEASURE_LIBRARY_AND_SOURCES.md) |
| Physically consistent scenarios, ledger unchanged | Met | [03](03_ENERGY_AND_EMISSIONS_SCENARIO_ENGINE.md) |
| Exported power reduces nothing; two Scope 2 views stay apart | Met | [03](03_ENERGY_AND_EMISSIONS_SCENARIO_ENGINE.md) |
| Interactions, exclusions, prerequisites; unknown is refused | Met for the influences listed. Others may exist | [04](04_MEASURE_INTERACTIONS.md) |
| Tested optimizer, limits, refusal instead of approximation | Met | [05](05_OPTIMIZATION_MATHEMATICS.md) |
| Separate reference; all combinations up to 12 measures | Met. "Separate" means a second program | [06](06_INDEPENDENT_OPTIMIZER_VERIFICATION.md) |
| Present value, rate of return, payback, currencies | Met | [07](07_PROJECT_ECONOMICS_AND_NPV.md) |
| Cost curve that adds up, with a warning | Met | [08](08_MARGINAL_ABATEMENT_COST_CURVES.md) |
| Years, replacement, targets | Met. **The year of each measure is set by a person**, not by the solver | [09](09_MULTI_YEAR_TRANSITION_PLANNING.md) |
| Sensitivity, robustness, no false probabilities | Met. Ranges are judgement | [10](10_SENSITIVITY_AND_UNCERTAINTY.md) |
| Plan for measurement | Met as a plan. IPMVP full text not read | [11](11_MONITORING_AND_VERIFICATION.md) |
| Separation, append-only versions, review, exports | Met | [12](12_SECURITY_AND_DATA_GOVERNANCE.md) |
| Studio with three panes, phone, two languages, states | Met | [13](13_PREMIUM_FRONTEND_AND_VISUAL_QA.md) |
| Demonstration, ten steps, without a network | Met | [14](14_EXECUTIVE_DEMONSTRATION.md) |
| Speed measured | Met | [15](15_PERFORMANCE_AND_RESOURCE_USE.md) |
| Earlier guarantees | Met | [16](16_FULL_REGRESSION_AND_CI.md) |

## Conditions of P06

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | Site survey of a real factory, with consent | Owner, pilot factory | Demonstration only |
| 2 | Offers, tariffs and lifetimes with dates | Owner, suppliers | Every plan with an invented value is marked illustrative |
| 3 | An outside engineer checks library, model and one plan | Owner | "Not reviewed by an outside engineer" stands in every answer |
| 4 | Somebody with the full IPMVP text checks the plan for measurement | Owner | A proposal |
| 5 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 6 | A real screen reader, real phones, a projector | Tester, presenter | NOT EVALUATED |

## Known limits

- "Best" means best among the measures entered and under these assumptions.
- One typical day a month for solar power; no weekly rest day.
- No tax, loans, subsidies, demand charges, remaining value; days of standstill are limited but not priced.
- Scope 3 and the making of new equipment are not counted.
- The class of evidence is a statement of the person who enters it.
- Lead times are rounded up to whole years, so early savings are understated.
- The two papers on cost curves were read only as abstracts.
- All tests and the second program were written by the author of the changes.

## Open from P01

| # | Action | Who |
|---|---|---|
| 1 | **Replace the exposed OpenWeather and Blynk keys** and confirm that the old ones are dead | Holder of the accounts |
| 2 | Protect `main`; turn on secret scanning and push protection | Repository administrator |
| 3 | Approve cost and address of the hosted demonstration. **With uploads it needs more memory than planned** ([P04, 12](../p04/12_LATENCY_MEMORY_AND_COST.md)) | Owner |
| 4 | Fluent Bangla review, and a test with VoiceOver or NVDA by a person | Reviewers |
| 5 | A second person calculates the four expected totals | Anyone with a spreadsheet |

## Open from P02

| # | Condition | Who |
|---|---|---|
| 1 | A person outside the project checks the method | Independent carbon accountant or verifier |
| 2 | An approved Bangladesh grid factor (B-05). P04 found a candidate document and did not approve it | Owner, two reviewers |
| 3 | Fluent review of the P02 texts | Reviewer |
| 4 | Database roles and containers on a real server | Whoever runs the server |

## Open from P03

| # | Condition | Who |
|---|---|---|
| 1 | Fluent review of the Bangla texts | Reviewer |
| 2 | A person judges and accepts the design | Owner |
| 3 | A real screen reader, iPhone and Android phone | Tester |
| 4 | One rehearsal on the real projector | Presenter |

## Open from P04

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | At least 200 consented bills from five issuers, labelled by two people | Owner, pilot factories | Accuracy NOT EVALUATED. A person confirms every value |
| 2 | An independent person writes and judges Copilot questions; at least 90 % refusals, at most 5 % unsupported answers | Owner | The Copilot stays "experimental" |
| 3 | Decisions on sources: whole IPCC chapters in the public repository, NDC 3.0, ECR 2023, licensed GHG Protocol texts | Owner | Only two IPCC chapters can be cited |
| 4 | Two people check the grid factor letter of 23 January 2025 | Carbon accountant and a second person | Real reports for Bangladesh stay blocked |
| 5 | A working malware scanner on the server | Whoever runs the server | A production service refuses uploads |
| 6 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 7 | Approval of provider, budget and data protection, if a language model is wanted | Owner | Off. Live generation NOT EVALUATED |

## Open from P05

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | 24 to 48 months of approved bills from several factories in Bangladesh, with consent | Owner, pilot factories | Forecasts stay "experimental" |
| 2 | A person outside the project runs the frozen test on them | Owner | Not validated |
| 3 | Known events and faults in these months | Factories | Detection NOT EVALUATED |
| 4 | Fluent review of the Bangla texts, a real screen reader, real phones | Reviewer, tester | NOT EVALUATED |
| 5 | Decision on who is told about flags, if a daily check is wanted | Owner | Checks on request only |

## Order of merging

PR 10, 11, 12, 13, 14, 15, then the P06 pull request, and only when the owner decides.
