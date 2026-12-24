# 01. Starting point and structure

## Starting point

P06 starts from the last commit of P05, `723255433cfc83ff7873329cbc68921928939034` ([pull request 15](https://github.com/akramrafid/CarbonOS/pull/15)). Its CI was green, and the ledger service passed again on the laptop before the first change: 772 tests, none failed.

| Phase | Verdict before P06 | Changed by P06? |
|---|---|---|
| P01 | **BLOCKED**: exposed OpenWeather and Blynk keys, and four other actions of the owner | No |
| P02 to P05 | **CONDITIONAL PASS** | No |

## Three things that are never mixed

| | What it is | Where it lives | May P06 change it? |
|---|---|---|---|
| Record and report | Approved bills, their calculation, locked reports | Ledger | **No** |
| Forecast (P05) | An estimate of the coming months, at most twelve | `esg_climate_forecast` | No, and **P06 does not read it** |
| Scenario (P06) | "If we did this, under these assumptions" | `esg_decarb_scenario`, class `PLANNING_ONLY` | Only by adding a new version |

A forecast of twelve months is not a path to 2030. The reference of a plan is therefore the base year repeated, with a growth rate that a person enters. The page and every export call it a reference, not a forecast.

## The path of a figure

```mermaid
flowchart LR
  A[Approved records and<br>valid calculation] -->|read only| B[Base year]
  C[Site survey, prices,<br>measures, each with a source] --> D[Checks]
  B --> D
  D -->|something is missing| R[Refusal with the reason]
  D --> E[Energy balance of<br>every combination]
  E --> F[Money over time]
  F --> G[Exact choice<br>under the limits]
  G --> H[Page]
  H -->|a person saves| I[(Version, never changed)]
  I --> J[Review by a second person]
  I --> K[Planning document, JSON, CSV]
```

There is no arrow back to the ledger. No ledger module knows the Studio; a test looks for it.

## Files

| File | Work |
|---|---|
| [decarb_measures.json](../../../inference/esg_rag/decarb_measures.json) | Library of measures, sources, units, limits of every input |
| [decarb_model.py](../../../inference/esg_rag/decarb_model.py) | Energy and emissions of one site |
| [decarb_economics.py](../../../inference/esg_rag/decarb_economics.py) | Present value, rate of return, payback |
| [decarb_optimizer.py](../../../inference/esg_rag/decarb_optimizer.py) | The choice |
| [decarb_plan.py](../../../inference/esg_rag/decarb_plan.py) | Checks the inputs and puts the four together. No database, no clock |
| [decarb_service.py](../../../inference/esg_rag/decarb_service.py), [decarb_router.py](../../../inference/esg_rag/decarb_router.py) | Base year, versions, review, exports, addresses |
| [0020_decarbonization_plans.py](../../../inference/esg_migrations/versions/0020_decarbonization_plans.py) | Two append-only tables |
| [studio/](../../../src/views/platform/esg/studio/) | The page |

No new package was added, neither for Python nor for the browser.

## What has a base year

| Condition | If not met |
|---|---|
| The period is a whole year | `BASE_PERIOD_NOT_A_YEAR` |
| It has a valid calculation | `NO_CALCULATION`, or a reason why the calculation is out of date |
| Every expected month has an approved record | `BASE_PERIOD_INCOMPLETE`, with the months |

In the demonstration, 2024–25 is a locked year with 8,268.0 tCO₂e in Scopes 1 and 2. For 2025–26 nine months have no approved record. **The Studio refuses to plan from it.** It does not fill the gap.

Scope 3 is not part of a plan. The page says so. Making the new equipment also causes emissions; they are not counted, and the page says that too.
