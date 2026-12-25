# 01. Starting point and what P07 stands on

## Starting point

P07 starts from the last commit of P06, `b5bc572b97666878e40bc6a0ea0aef8e4b08c0b2` ([pull request 16](https://github.com/akramrafid/CarbonOS/pull/16)). All six CI runs of that commit were green (push [51561616925](https://github.com/akramrafid/CarbonOS/actions/runs/51561616925), [51561616922](https://github.com/akramrafid/CarbonOS/actions/runs/51561616922), [51561616893](https://github.com/akramrafid/CarbonOS/actions/runs/51561616893); pull request [51561625118](https://github.com/akramrafid/CarbonOS/actions/runs/51561625118), [51561625001](https://github.com/akramrafid/CarbonOS/actions/runs/51561625001), [51561625015](https://github.com/akramrafid/CarbonOS/actions/runs/51561625015)).

| Phase | Verdict before P07 | Changed by P07? |
|---|---|---|
| P01 | **BLOCKED**: exposed OpenWeather and Blynk keys, and four other actions of the owner | No |
| P02 to P06 | **CONDITIONAL PASS** | No |

## What was there, and what happened to it

| Found at the start | In P07 |
|---|---|
| A catalogue of disclosures (GRI, IFRS S2, ESRS) with coverage and answers for each period | Kept unchanged, under "Disclosures and boundaries". It has no dates of validity and no duties |
| An export of CBAM declarations, withdrawn in P02, answers 410 | **Stays withdrawn.** P07 writes supporting data for an importer, not a declaration |
| Scope 3 records with draft, review and approval | Used as they are. Accepted supplier figures enter as drafts |
| Documents with extraction, approval, hash, virus scan status and dates | Used as evidence. A document counts only when it is approved |
| Organization on every row, database rules in PostgreSQL | Extended for the first time to two organizations that work together ([12](12_SECURITY_PRIVACY_AND_TENANT_ISOLATION.md)) |
| Forecasts (P05) and plans (P06) | **Not read.** Neither can support a disclosure |

## The path of a figure

```mermaid
flowchart LR
  S[Published text] -->|read, hash, provision| R[Registry of sources<br>and requirements]
  L[(Ledger:<br>approved, calculated)] -->|read only| E[Readiness]
  D[(Approved documents)] --> E
  R --> E
  P[Statements about the company,<br>reviewed by a second person] --> E
  E --> G[Gaps with a next step]
  E --> K[Package: open points first]
  U[Supplier, own organization] -->|answer and shared files| V[Checks and a person]
  V -->|accepted line becomes a draft| L2[Scope 3 draft in the ledger]
  L2 -->|normal review of the ledger| L
```

The only arrow into the ledger ends at a draft. It uses the same function as a person who types a Scope 3 record, with the same rules and the same review.

## Files

| File | Work |
|---|---|
| [compliance_sources.json](../../../inference/esg_rag/compliance_sources.json), [compliance_requirements.json](../../../inference/esg_rag/compliance_requirements.json) | 25 sources; 9 framework versions, 77 requirements, 12 statements about the company, in English and Bangla |
| [compliance_engine.py](../../../inference/esg_rag/compliance_engine.py) | Dates, applicability, eight classes. No database, no clock |
| [cbam.py](../../../inference/esg_rag/cbam.py), [cbam_defaults.json](../../../inference/esg_rag/cbam_defaults.json) | Scope of CN codes, embedded emissions, default values |
| [footprint.py](../../../inference/esg_rag/footprint.py) | Product footprint, preparation only |
| [supplier_checks.py](../../../inference/esg_rag/supplier_checks.py) | What is wrong or unclear in a supplier's answer |
| [compliance_service.py](../../../inference/esg_rag/compliance_service.py), [supplier_service.py](../../../inference/esg_rag/supplier_service.py), [compliance_router.py](../../../inference/esg_rag/compliance_router.py) | Records, reviews, exchange, exports, addresses |
| [0021 migration](../../../inference/esg_migrations/versions/0021_compliance_and_suppliers.py) | Eight tables, six of them append-only |
| [compliance/](../../../src/views/platform/esg/compliance/) | The page |

No new package was added, neither for Python nor for the browser.

## Versions that stay

The accounting modules, the P05 files with fixed hashes and the P06 model are unchanged. Proof: [18](18_FULL_REGRESSION_AND_CI.md).
