# 01. Starting point and dependencies

- **Branch:** `upgrade/carbonos-v4-p05`
- **Base:** `97654436539f9268ab0b9e7d935b9e225dee4109`, the last commit of P04 (pull request 14, open)
- **Merged or deployed so far:** nothing. Pull requests 10 to 14 are untouched.

## The base before any change

| Check on `9765443` | Result |
|---|---|
| Ledger service, SQLite | 726 run, 41 skipped, 0 failed |
| Ledger service, PostgreSQL 16 | 726 run, 1 skipped, 0 failed |
| JavaScript | 204 of 204 |
| Orchestrator, claims | Pass |

## Conditions of the earlier phases

P05 resolves none of them. The full list with the people responsible is in [15](15_P05_ACCEPTANCE_REPORT.md).

| Phase | Verdict |
|---|---|
| P01 | **BLOCKED**. The exposed OpenWeather and Blynk keys count as compromised until they are replaced |
| P02 | CONDITIONAL PASS |
| P03 | CONDITIONAL PASS |
| P04 | CONDITIONAL PASS |

## What was there and is used

| Need of P05 | Existing part |
|---|---|
| Monthly consumption | Approved activity records of the ledger, with days, unit, meter and evidence |
| Emissions of a record | Stored lines of the newest valid calculation. Nothing is calculated a second time |
| Changes of value | Superseded records with the time of their approval |
| Who may do what | Roles and the rule that nobody closes a matter about their own record |
| History of an alert | The audit trail with its hash chain |
| Separation of organizations | Query filters, and row-level security in PostgreSQL |
| Page | Components, colours and type of P03 |

## What was missing

| Missing | Answer in P05 |
|---|---|
| Any forecast from ledger data. The only older code that uses the word is the weather part of the farm tools | New engine, [03](03_FORECASTING_MODEL_RESEARCH.md) |
| Real monthly consumption to test on. The demonstration is fictional | Two public data sets, below |
| A way to show time and a range in one chart | `TimeChart`, [10](10_PREMIUM_FRONTEND_INTEGRATION.md) |

## Public data

| | Customers in Portugal | US states |
|---|---|---|
| Content | Electricity of 370 customers, businesses and others | Industrial electricity sales of 50 states and the capital district |
| Months | 48, 2011 to 2014. Many start later | 120, 2016 to 2025 |
| Source | UCI, Trindade 2015, [doi 10.24432/C58C86](https://doi.org/10.24432/C58C86) | US Energy Information Administration, [form 861M](https://www.eia.gov/electricity/data/eia861m/) |
| Rights | CC BY 4.0 | Public domain |
| Used for | One half for choosing, the other half once for confirming | Confirming only |

Both are stored as monthly tables with their SHA-256 in [manifest.json](../../../inference/esg_rag/eval_data/climate/manifest.json). [build_public_series.py](../../../scripts/climate/build_public_series.py) makes them again from the original files.

**Neither contains a factory in Bangladesh, natural gas or diesel.**

## New dependencies

None. The engine uses numpy, which the service already had. scikit-learn was used once in the study, on the laptop, and is not needed by the product.
