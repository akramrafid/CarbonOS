<p align="center">
  <img src="docs/readme/hero.svg" width="100%" alt="CarbonOS 4.0. Animation: values are read from an electricity bill, one person enters them, another approves them, an approved factor is applied and the emissions figure is locked. The values are invented.">
</p>

<p align="center">
  <a href="https://github.com/akramrafid/CarbonOS/actions/workflows/esg-ci.yml"><img src="https://github.com/akramrafid/CarbonOS/actions/workflows/esg-ci.yml/badge.svg?branch=main" alt="State of the tests of the ESG service"></a>
  <a href="https://github.com/akramrafid/CarbonOS/actions/workflows/frontend-quality.yml"><img src="https://github.com/akramrafid/CarbonOS/actions/workflows/frontend-quality.yml/badge.svg?branch=main" alt="State of the tests of the web app"></a>
  <a href="https://github.com/akramrafid/CarbonOS/actions/workflows/demo-rehearsal.yml"><img src="https://github.com/akramrafid/CarbonOS/actions/workflows/demo-rehearsal.yml/badge.svg?branch=main" alt="State of the rehearsals of the demonstration"></a>
</p>

<p align="center">
  <a href="#run-it-locally">Run it</a> ·
  <a href="#system-design">System design</a> ·
  <a href="#ai-design">AI design</a> ·
  <a href="#the-engines">Engines</a> ·
  <a href="#what-works-today">What works today</a> ·
  <a href="#documents">Documents</a>
</p>

CarbonOS helps organisations in Bangladesh turn utility bills and activity records into a greenhouse gas inventory that someone else can check. It is a **working prototype**, not a certified product.

- **Two people for every record.** One enters it, another approves it.
- **One place calculates.** The server works in exact decimals, from approved records and approved factors.
- **Every total opens** down to its formula, its factor and its bill.
- **A locked report stays as it is.** A correction creates a new version.
- **Unknown is never zero.** Where something is missing, the page says what.

## A look inside

| | |
|---|---|
| <img src="docs/readme/screens/vault.jpg" alt="Evidence Vault: a demonstration bill beside the values read from it"><br>**Evidence Vault.** The bill beside the values read from it | <img src="docs/readme/screens/studio.jpg" alt="Decarbonization Studio: 12 of 19 measures chosen, 15.4 percent less than the base year"><br>**Decarbonization Studio.** The best measures for a budget. Here the goal is missed, and the page says so |
| <img src="docs/readme/screens/forecast.jpg" alt="Climate Intelligence: an estimate for the next month with its range"><br>**Climate Intelligence.** An estimate always comes with its range | <img src="docs/readme/screens/compliance.jpg" alt="Compliance Command Center: list of open points by framework"><br>**Compliance Command Center.** What is open and who can close it |
| <img src="docs/readme/screens/earth.jpg" alt="Earth Observatory: two satellite images of the same place side by side"><br>**Earth Observatory.** Two real Sentinel-2 images of one place | <img src="docs/readme/screens/monitoring.jpg" alt="Industrial Monitoring: energy of a simulated factory"><br>**Industrial Monitoring.** A simulated factory, marked as one |

Shapla Textiles, the company in these pictures, is fictional.

## System design

<img src="docs/readme/system.svg" width="100%" alt="System design. Browser, phone and supplier use the web app; simulated meter gateways use their own entrance. The ESG service holds eight parts: accounting, documents, Copilot, forecast, decarbonization, compliance, earth and meters. Below it are PostgreSQL, the document store and separate processes.">

| Part | Where | Notes |
|---|---|---|
| Web app | [`src/`](src) | Next.js 16, React 19. English and Bangla. Shows figures, never calculates official ones |
| ESG service | [`inference/esg_app.py`](inference/esg_app.py), [`inference/esg_rag/`](inference/esg_rag) | FastAPI. The only source of ledger figures. PostgreSQL, or SQLite on one computer |
| Document reader | `python -m esg_rag.document_worker` in `inference/` | Reads uploaded files in a process of its own. `offline.sh` and Compose start it |
| Research tools | [`inference/main.py`](inference/main.py), [`inference/carbon_monitoring/`](inference/carbon_monitoring) | Satellite, forest and crop models. Heavy, and separate from the ESG service |
| Farmer service | [`backend/`](backend) | Django. Farmer accounts and saved crop photos |
| Demonstration data | [`inference/esg_rag/demo_fixture/`](inference/esg_rag/demo_fixture) | Versioned and checksummed, with totals from a separate calculation |
| Development workflow | [`orchestrator/`](orchestrator), [`agents/`](agents) | See [AGENTS.md](AGENTS.md) |

### The accounting engine

<img src="docs/readme/ledger.svg" width="100%" alt="The way of a record: draft, submitted, approved by a second person, calculated, locked. A later correction creates a new version. Every total opens to line, formula, factor and bill. The audit trail is a hash chain.">

- **Pure functions.** The calculation has no database, network or clock. The same input always gives the same result.
- **A report can be calculated again** from its own lines, by the method it was locked under, even after factors change.
- **Uncertainty** is worked out with shared sources of error. One wrong factor affects every line that uses it.
- **The database refuses changes** to audit events and locked reports, whoever asks.

Read the [accounting method](docs/esg/ACCOUNTING_METHODOLOGY.md).

### Security

<img src="docs/readme/security.svg" width="100%" alt="Six locks between a request and a record: sign-in, membership, role, second person, row-level security in the database, audit trail.">

Our tests call the routes of the service as a member of another organisation. A new route that takes an identifier has to join this test. People can be limited to single facilities: the service filters every query, and PostgreSQL filters once more. A new route is closed to them until somebody opens it by name. All checks are our own; there has been no outside penetration test. More in the [security report](docs/carbonos-v4/p09-r01/11_SECURITY.md).

## AI design

<img src="docs/readme/ai.svg" width="100%" alt="AI design. Reading a document: upload, reader, bill profile, rules, two people. Answering a question: who is asking, six reading tools, enough evidence? If yes, an answer with its source; if no, a refusal with a reason.">

| Question | Answer |
|---|---|
| Which language model writes the answers? | None. Answers quote documents and stored records, and no document goes to an AI provider |
| How does the search work? | By words, with a Bangla–English glossary. Search by meaning (multilingual E5, fusion, reranking) can be switched on |
| Where do numbers come from? | From stored calculations, or from table cells with row, column, unit and page. All 70 table questions of the test were answered correctly |
| What if the evidence is missing? | It refuses. In tests it refused 86 to 92 % of the questions it could not answer |
| How often is an answer unsupported? | In 7 to 12 % of the test questions. **The goal was 5 %, so the Copilot stays experimental** |
| Can it approve a bill or change a factor? | No. It has six tools, and none of them writes |

How it was tested: [reading bills](docs/carbonos-v4/p04/04_OCR_DATASET_AND_EVALUATION.md), [search](docs/carbonos-v4/p04/06_BILINGUAL_RETRIEVAL_ENGINE.md), [Copilot](docs/carbonos-v4/p04/08_CLIMATE_COPILOT_AND_TOOLS.md).

## The engines

<img src="docs/readme/engines.svg" width="100%" alt="Six engines: Forecast, Decarbonization Studio, Compliance, Earth Observatory, Industrial Monitoring, Supplier network. All are experimental or a demonstration.">

| Engine | How it works | What the tests showed |
|---|---|---|
| **Forecast** | Last year's month, corrected by the newest yearly change. Learned models were compared and are not used | 8 % less error than "same month last year" on 150 electricity customers in Portugal; practically nothing gained from six months on. Bangladesh: not known |
| **Decarbonization Studio** | Works out the energy balance again for every combination of measures, so no saving is counted twice | 2,100 random plans gave the same best choice in a second program. All costs shown are invented |
| **Compliance** | GRI, IFRS S2, CBAM and rules of Bangladesh, each with version, provision and source | Lists gaps and never says that a company complies. No lawyer has checked it |
| **Earth Observatory** | Sentinel-2 and Landsat with cloud masks; a hidden pixel stays hidden | Our own land-cover model reached 34 % agreement in a new region and was thrown away. No tonnes, no credits |
| **Industrial Monitoring** | Counters, balances, peaks, comparison with bills, incidents | 100,000 simulated readings with faults: none lost, none stored twice. Checks run by a timer, for simulated meters only. The rule for unusual use missed its limits twice and is off |
| **Carbon Projects** | Compares a project with the published conditions of a method, follows every figure to its source, and refuses number ranges that overlap. Units are written down from a registry's document, never made here | 25,000 random cases gave the same answers in a second program; of 40 simultaneous attempts to use the same units, one succeeds. It names no amount of tonnes and no price, and it is no registry |
| **Supplier network** | A supplier shares single documents with one buyer and can take them back | Tested by the team; no real supplier has used it |

### From a meter to a decision

<img src="docs/readme/monitoring.svg" width="100%" alt="The way of a reading: simulated gateway, entrance, stored reading, quality, energy. Fixed rules, started by a person or by a timer, open an incident that two people close. Notices go to a file on the same computer. Old readings are copied into files that can be checked, and nothing is deleted. The ledger is closed to simulated readings, and no machine is ever switched from here.">

The encrypted way was tested on one computer with invented certificates: expired, withdrawn, foreign and forged ones are refused, and a message that was cut off arrives once. Details: [transport](docs/carbonos-v4/p09-r01/08_ENCRYPTED_TRANSPORT.md), [timer](docs/carbonos-v4/p09-r01/07_AUTOMATED_INCIDENTS.md), [retention](docs/carbonos-v4/p09-r01/09_RETENTION.md), [the failed search for a better rule](docs/carbonos-v4/p09-r01/04_ANOMALY_EXPERIMENTS.md).

## What works today

[`inference/capabilities.json`](inference/capabilities.json) is the source of this list, and the site shows it at `/company/trust`.

| Area | Status |
|---|---|
| Scope 1 and 2 accounting, locked reports, audit trail, bill evidence | Works and is tested. No outside party has reviewed it |
| Scope 3 | Counts only the categories a user enters |
| Demonstration workspace, Industrial Monitoring, Carbon Projects | Work with an invented company, simulated readings and simulated units |
| Forecasts, unusual records, Copilot, decarbonization plans, compliance, suppliers, forest, biochar, rooftop solar and crop tools | Experimental. Nothing they produce reaches the ledger by itself |
| EU CBAM export, forest credit volumes, registry export | Withdrawn, because the results were wrong or unsupported |
| Issue or sale of carbon credits, payments to farmers, connected sensors, links to any registry or government body | Do not exist |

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

## Checks

```bash
npm test && npm run lint && npm run typecheck && npm run build
npm run check:claims
.venv/bin/python -m unittest discover -s tests -p "test_esg*.py"
```

Results of phase P10 in CI ([report](docs/carbonos-v4/p10/16_REGRESSION_AND_CI.md)):

| Check | Result |
|---|---|
| Tests of the ESG service, on SQLite and on PostgreSQL 16 | 1,274 run on each, 0 failed |
| Browser tests | Desktop 287, tablet 276, phone 275, Firefox and WebKit 308 passed |
| Rehearsals of the demonstration without a network | Passed in Chromium, Firefox and WebKit |
| Mutation tests: errors planted in the calculation and noticed | 88.28 to 98.98 % in twelve files |

CI also scans for secrets, audits the dependencies and checks the texts for claims that the software cannot support.

## Documents

| Phase | Subject | Result |
|---|---|---|
| [P00](docs/carbonos-v4/p00/01_FULL_SYSTEM_AUDIT.md) | Full audit that the later phases answer | Done |
| [P01](docs/carbonos-v4/p01/00_EXECUTIVE_SUMMARY.md) | Security and claims | **Blocked** on actions of the owner |
| [P02](docs/carbonos-v4/p02/00_EXECUTIVE_SUMMARY.md) | Accounting | Conditional pass |
| [P03](docs/carbonos-v4/p03/00_EXECUTIVE_SUMMARY.md) | Interface | Conditional pass |
| [P04](docs/carbonos-v4/p04/00_EXECUTIVE_SUMMARY.md) | Documents and Copilot | Conditional pass |
| [P05](docs/carbonos-v4/p05/00_EXECUTIVE_SUMMARY.md) | Forecasts and unusual records | Conditional pass |
| [P06](docs/carbonos-v4/p06/00_EXECUTIVE_SUMMARY.md) | Decarbonization plans | Conditional pass |
| [P07](docs/carbonos-v4/p07/00_EXECUTIVE_SUMMARY.md) | Compliance and suppliers | Conditional pass |
| [P08](docs/carbonos-v4/p08/00_EXECUTIVE_SUMMARY.md) | Earth Observatory | Conditional pass |
| [P09](docs/carbonos-v4/p09/22_P09_ACCEPTANCE_REPORT.md) | Industrial Monitoring | Conditional pass for the software; **blocked** for real devices |
| [P09-R01](docs/carbonos-v4/p09-r01/13_ACCEPTANCE_MATRIX.md) | Repairs to P09 | Seven of eight repairs meet their goals; finding unusual use does **not** |
| [P10](docs/carbonos-v4/p10/17_ACCEPTANCE_MATRIX.md) | Carbon projects and integrity of units | Conditional pass for the isolated software. Real credits, a registry and real reviewers stay **blocked** |

The project gives these results to itself. "Conditional pass" means that the software works in its tests, while some goals were missed or real data and outside review are still lacking. Each report says which.

`PRODUCT.md`, `PROJECT_REVIEW.md` and `plan.md` are historical and contain claims that were never true. The moving pictures on this page are drawn by [`docs/readme/draw.py`](docs/readme/draw.py).
