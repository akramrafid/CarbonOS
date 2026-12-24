# CarbonOS

CarbonOS helps organisations in Bangladesh turn utility bills and activity records into a greenhouse gas inventory that someone else can check. It is a **working prototype**, not a certified product.

- One person enters a record, another approves it.
- The server calculates, in exact decimals, from approved records and approved factors.
- Every total opens down to its formula, its factor and its bill.
- A locked report cannot be changed. A correction creates a new version.

## What works today

The list below is a summary. [`inference/capabilities.json`](inference/capabilities.json) is the source, and the site shows it at `/company/trust`.

| Area | Status |
|---|---|
| Scope 1 and 2 accounting, locked reports, audit trail, bill evidence | Works and is tested. No outside party has reviewed it |
| Scope 3 | Counts only the categories a user enters |
| Demonstration workspace | Works. The company, Shapla Textiles, is fictional |
| Forecasts, unusual records, Copilot, forest, biochar, rooftop solar and crop tools | Experimental. Nothing they produce reaches the ledger |
| EU CBAM export, forest credit volumes, registry export | Withdrawn, because the results were wrong or unsupported |
| Carbon credits, payments to farmers, connected sensors, links to any registry or government body | Do not exist |

There is no approved grid emission factor for Bangladesh in the software. An organisation must enter one with its source, and a second person must approve it. The demonstration uses an invented value and says so.

## Run it locally

You need Node.js 22 or later and Python 3.12.

```bash
npm ci
python3.12 -m venv .venv
.venv/bin/pip install -r inference/requirements-esg.txt
scripts/demo/offline.sh
```

Then open <http://127.0.0.1:3000/platform/esg>. This starts the web app and the ESG service on your computer and creates the fictional company. After the first build it needs no network. To read scanned bills, also install Tesseract with the Bangla language (`ben`).

| Command | Use |
|---|---|
| `scripts/demo/offline.sh build` | Build ahead of time, while a network is available |
| `scripts/demo/offline.sh reset` | Delete the local demonstration data (stop the service first) |
| `node scripts/demo/rehearse.mjs --runs 10 --no-network` | Rehearse the whole demonstration in a real browser and compare every total |

For development, run `npm run dev` and, in `inference/`, `uvicorn esg_app:app --port 8000`. Copy `.env.example` first and fill in only what you use. Never commit a real key.

## How it is built

| Part | Where | Notes |
|---|---|---|
| Web app | `src/` | Next.js 16, React 19. English and Bangla. Shows figures, never calculates official ones |
| ESG service | `inference/esg_app.py`, `inference/esg_rag/` | FastAPI. The only source of ledger figures. PostgreSQL, or SQLite on one computer |
| Research tools | `inference/main.py`, `inference/carbon_monitoring/` | Satellite, forest and crop models. Heavy, and separate from the ESG service |
| Document reader | `python -m esg_rag.document_worker` in `inference/` | Reads uploaded files in a process of its own. `offline.sh` and Compose start it |
| Farmer service | `backend/` | Django. Farmer accounts and saved crop photos |
| Demonstration data | `inference/esg_rag/demo_fixture/` | Versioned and checksummed, with totals from a separate calculation |
| Development workflow | `orchestrator/`, `agents/` | See [AGENTS.md](AGENTS.md) |

## Checks

```bash
npm test && npm run lint && npm run typecheck && npm run build
node scripts/check_claims.mjs
.venv/bin/python -m unittest discover -s tests -p "test_esg*.py"
```

CI also runs the tests on PostgreSQL, mutation tests of the calculation, a secret scan, dependency audits and browser tests.

## Documents

- [Accounting method](docs/esg/ACCOUNTING_METHODOLOGY.md)
- Phase reports: [P06 decarbonization plans](docs/carbonos-v4/p06/00_EXECUTIVE_SUMMARY.md) (conditional pass), [P05 forecasts and unusual records](docs/carbonos-v4/p05/00_EXECUTIVE_SUMMARY.md) (conditional pass), [P04 documents and Copilot](docs/carbonos-v4/p04/00_EXECUTIVE_SUMMARY.md) (conditional pass), [P03 interface](docs/carbonos-v4/p03/00_EXECUTIVE_SUMMARY.md) (conditional pass), [P02 accounting](docs/carbonos-v4/p02/00_EXECUTIVE_SUMMARY.md) (conditional pass), [P01 security and claims](docs/carbonos-v4/p01/00_EXECUTIVE_SUMMARY.md) (**blocked** on actions of the owner)
- [Full audit that these phases answer](docs/carbonos-v4/p00/01_FULL_SYSTEM_AUDIT.md)

`PRODUCT.md`, `PROJECT_REVIEW.md` and `plan.md` are historical and contain claims that were never true.
