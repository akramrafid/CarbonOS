# 00. Executive summary

CarbonOS 4.0, phase P06: choosing measures that lower emissions, and planning the investment.

## Verdict: **CONDITIONAL PASS**

CarbonOS can now work out which measures fit a budget, what they would save together, and what happens if an assumption is wrong. The calculation is exact within its model, and a second program confirms it. **All costs and savings shown so far are invented.** No factory in Bangladesh, no supplier offer and no outside engineer stands behind them. A real investment cannot be decided with it yet.

**P01 remains BLOCKED. P02 to P05 remain CONDITIONAL PASS.** The most urgent: the old OpenWeather and Blynk keys are still in the public history and must be replaced.

| Question | Answer |
|---|---|
| What does it start from? | The approved bills of one whole year. With a gap in the year it refuses |
| Does it know prices? | **No.** Every price and saving is entered with its source. A measure that lacks one is not recommended |
| Are savings counted twice? | No. The energy balance is worked out again for every combination |
| Is the choice really the best? | Yes, among the measures entered and under the assumptions. 2,100 random plans gave the same answer in a second program that tries everything |
| Is it artificial intelligence? | No. It is arithmetic and complete comparison |
| Can a plan change the ledger or a report? | No. Tests compare every row before and after |
| Are the reductions verified? | **No.** They are planning estimates. A saving has to be measured after the work |
| Is it a path to 2030? | No forecast. It repeats the base year and changes what the measures change |
| Does it work without the internet? | Yes |
| Is it ready for paying customers? | **No** |

## The demonstration in four figures

Fictional company, invented costs, budget 60 million BDT:

| | |
|---|---|
| Measures chosen | 12 of 19, for 59.95 million |
| Emissions in 2030 against 2024–25 | −15.4 %. **The target of −25 % is not reached**; that would need 127.5 million |
| Net present value over ten years | 41.8 million |
| The same with everything unfavourable | **−50.3 million** |

## Each capability on its own

| Capability | Class |
|---|---|
| Library of 23 measures | Mechanisms with sources; three only described; **not reviewed by an outside engineer** |
| Energy, emissions, overlap | Verified internally |
| Choice under limits | Verified internally, exact |
| Money over time, cost curve | Verified internally |
| Years, targets, cases | Verified internally; ranges of the cases are judgement |
| Versions, review by a second person, exports | Verified internally |
| Plan of the fictional company | Demonstration only |
| Plan for a real factory | **Blocked**: no survey, no offers, no approved grid factor |
| Measured savings | Not offered |

"Verified internally" means tested by the team that built it.

## What the owner has to do

1. Replace the exposed keys (P01).
2. Find one factory for a site survey, with consent.
3. Get real offers, tariffs and lifetimes, with dates.
4. Name an engineer outside the project who checks the library, the model and one plan.
5. Have the Bangla texts read by a fluent person.

All open conditions of the six phases: [17](17_P06_ACCEPTANCE_REPORT.md).

## Where to read more

| | |
|---|---|
| [01](01_BASELINE_AND_ARCHITECTURE.md) Starting point and structure | [10](10_SENSITIVITY_AND_UNCERTAINTY.md) What if an assumption is wrong |
| [02](02_MEASURE_LIBRARY_AND_SOURCES.md) Measures and sources | [11](11_MONITORING_AND_VERIFICATION.md) From estimate to measured result |
| [03](03_ENERGY_AND_EMISSIONS_SCENARIO_ENGINE.md) Energy and emissions | [12](12_SECURITY_AND_DATA_GOVERNANCE.md) Security |
| [04](04_MEASURE_INTERACTIONS.md) Overlap of measures | [13](13_PREMIUM_FRONTEND_AND_VISUAL_QA.md) Interface, with pictures |
| [05](05_OPTIMIZATION_MATHEMATICS.md) The choice | [14](14_EXECUTIVE_DEMONSTRATION.md) The demonstration |
| [06](06_INDEPENDENT_OPTIMIZER_VERIFICATION.md) Checked a second way | [15](15_PERFORMANCE_AND_RESOURCE_USE.md) Speed and memory |
| [07](07_PROJECT_ECONOMICS_AND_NPV.md) Money over time | [16](16_FULL_REGRESSION_AND_CI.md) Tests and CI |
| [08](08_MARGINAL_ABATEMENT_COST_CURVES.md) Cost curve | [17](17_P06_ACCEPTANCE_REPORT.md) **Acceptance report** |
| [09](09_MULTI_YEAR_TRANSITION_PLANNING.md) Year by year | [18](18_PHASE_P07_HANDOFF.md) Hand-over to P07 |
