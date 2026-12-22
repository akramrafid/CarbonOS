# 02. Engine completeness matrix

| Class | Meaning |
|---|---|
| **VERIFIED** | Implemented, tested, and re-run in this audit |
| **PARTIAL** | Useful code exists, with gaps or defects that limit what we can claim |
| **DEMO** | Shows simulated or illustrative data only |
| **MISSING** | No implementation found |
| **BLOCKED** | Cannot be completed without something outside the codebase |

Issue IDs refer to [01](01_FULL_SYSTEM_AUDIT.md).

## 1. Summary

| Engine | Overall | In one sentence |
|---|---|---|
| A. Carbon accounting | **PARTIAL**, strongest engine | Scope 1 and 2 are sound; uncertainty, energy totals and some lock rules need correction |
| B. AI climate intelligence | **PARTIAL** | Document extraction and the cited copilot exist; forecasting and anomaly detection do not |
| C. Satellite and dMRV | **DEMO**, some PARTIAL parts | Good evidence plumbing around an invalid crediting method |
| D. Decarbonisation planning | **MISSING** | A planned menu item only |
| E. Compliance and evidence | **PARTIAL** | Good evidence chain; CBAM export must be withdrawn |
| F. Supplier and industrial network | **PARTIAL** | Supplier records exist; no portal or meter integration |
| G. Registry and project integrity | **DEMO** | Sandbox only; no registry connection |
| H. Enterprise security and data platform | **PARTIAL** | Strong tenant isolation in ESG; uneven elsewhere |

## 2. Capability detail

### A. Carbon accounting

| Capability | Class | Notes |
|---|---|---|
| Scope 1 fuels and refrigerants | VERIFIED | Decimal arithmetic, dated factors |
| Scope 2 location- and market-based | VERIFIED | Refuses combined-margin factors; no silent default |
| Bangladesh grid factor | BLOCKED | We found no official grid-average factor from DoE or BPDB. A derivation exists in `factors/bd_grid`, and needs approval by a second person |
| Uncertainty | PARTIAL | H-02, M-02 |
| Energy balance | PARTIAL | H-05 |
| Organisational boundary | PARTIAL | H-03, C-03 |
| Base-year recalculation | PARTIAL | M-01, M-04 |
| Lock, snapshot, restatement | PARTIAL | C-04, H-04 |
| Factor governance | PARTIAL | Two-person approval works; no retirement (M-06) |

**Scope 3.** All 15 categories can be recorded with a method, factor, source and approval. None has its own calculation engine, so the user supplies the factor. The class describes usefulness today.

| Category | Class | What a real implementation needs |
|---|---|---|
| 1 Purchased goods and services | PARTIAL | Supplier-specific and material factors (cotton, yarn, dye, scrap, clinker) |
| 2 Capital goods | PARTIAL | Asset register link |
| 3 Fuel- and energy-related | PARTIAL | Can be derived from Scope 1 and 2 activity; best first automation |
| 4 Upstream transport | PARTIAL | Tonne-km by mode |
| 5 Waste | PARTIAL | Waste type and treatment route |
| 6 Business travel | PARTIAL | Travel export |
| 7 Employee commuting | PARTIAL | Survey template; factory buses matter here |
| 8 Upstream leased assets | PARTIAL | Lease boundary rules |
| 9 Downstream transport | PARTIAL | Incoterm split with category 4 |
| 10 Processing of sold products | PARTIAL | Relevant to yarn, fabric, billet |
| 11 Use of sold products | PARTIAL | Lifetime energy model |
| 12 End of life | PARTIAL | Treatment mix by market |
| 13 Downstream leased assets | PARTIAL | Lease boundary rules |
| 14 Franchises | PARTIAL | Low relevance to first customers |
| 15 Investments | PARTIAL | Attribution by asset class; needed by banks |

### B. AI climate intelligence

| Capability | Class | Notes |
|---|---|---|
| Bill and document extraction with source regions | PARTIAL | Works on test documents; no benchmark on real Bangladeshi bills |
| Bangla OCR | PARTIAL | Depends on Tesseract; accuracy on real bills NOT EVALUATED |
| Cited retrieval, English and Bangla | PARTIAL | nDCG@5 of 0.94 on a test set written by the authors, as reported in the phase 04B documents. Not independent |
| Refusal when evidence is weak | PARTIAL | 0.275 on `main`, 0.850 on the unmerged 04B recovery, per its report. That candidate was not promoted |
| Forecasting | MISSING | |
| Anomaly detection | MISSING | The "AI Fraud Detection" page is static text |
| Crop disease | DEMO | No trained checkpoint in the repository; H-10 |

### C. Satellite and dMRV

| Capability | Class | Notes |
|---|---|---|
| Satellite index retrieval | PARTIAL | Works with credentials; live providers NOT EVALUATED |
| Biomass estimate | DEMO | Trained on synthetic data (M-09) |
| Forestry (VM0047) | DEMO | The method requires matched control plots; the code uses simulated donors (C-02) |
| Mangrove (VM0033) | DEMO | Same crediting defect |
| Biochar (VM0044) | PARTIAL | Structure is reasonable; the permanence equation was not verified against its source, and M-13 applies |
| Solar (AMS-I.D) | PARTIAL | Simple and testable; needs an approved grid factor and real meter data |
| AWD rice | MISSING | Marketing page only |
| Livestock | MISSING | |
| IoT, MQTT, LoRaWAN | MISSING | Claimed on a public page (C-06) |
| Evidence vault | PARTIAL | Content-addressed; object lock depends on configuration |

### D. Decarbonisation planning

Forecast baseline, abatement cost curve, scenarios, optimiser and target tracking are all **MISSING**. Section 3 gives a design.

### E. Compliance and evidence

| Framework | Class | Position on 23 December 2026 |
|---|---|---|
| GHG Protocol Corporate and Scope 2 | PARTIAL | Matches current rules. The revised Scope 2 standard is [due in Q4 2028](https://ghgprotocol.org/blog/scope-2-market-based-method-update-2025-2026-public-consultation-current-status) |
| ISO 14064-1:2018 | PARTIAL | [Still the current edition](https://www.iso.org/standard/66453.html). No verification has been performed |
| IFRS S2 | PARTIAL | Template exists. [December 2025 amendments](https://www.ifrs.org/news-and-events/news/2025/12/issb-issues-targeted-amendments-ifrs-s2/) apply from 1 January 2027 |
| GRI | PARTIAL | Uses GRI 302 and 305. [GRI 102](https://globalreporting.org/pdf.ashx?id=29514) and [GRI 103](https://globalreporting.org/pdf.ashx?id=29537) apply to reports from 1 January 2027 |
| EU CBAM | DEMO, withdraw | C-01. The [definitive regime](https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism/cbam-definitive-regime_en) began on 1 January 2026 |
| EUDR | DEMO | M-12. [Applies from 30 December 2026](https://trade.ec.europa.eu/access-to-markets/en/news/delay-until-december-2026-and-other-developments-implementation-eudr-regulation) for large and medium operators |
| Bangladesh Bank climate disclosure | MISSING | [Guideline based on IFRS S1 and S2](https://www.ifrs.org/content/dam/ifrs/publications/sustainability-jurisdictions/pdf-profiles/bangladesh-ifrs-profile.pdf) for banks and finance companies |
| SREDA energy audit | MISSING | [Mandatory for designated large consumers](https://ieefa.org/resources/navigating-energy-efficiency-bangladeshs-energy-security) |
| Bangladesh Carbon Market Framework | BLOCKED | Cabinet considered the framework [on 7 December 2026](https://www.thedailystar.net/news/environment/news/bangladesh-wants-turn-emission-cuts-cash-heres-how-4360886). A national registry is proposed, with no published interface |

The report templates label their references "to be verified" and disclaim compliance. Keep that wording.

### F, G and H

| Capability | Class | Notes |
|---|---|---|
| Supplier records and requests | PARTIAL | No supplier login |
| Meter and ERP connectors | MISSING | File upload only |
| Registry and JCM bridge | DEMO | Labelled sandbox; H-07 and M-14 |
| Marketplace and payments | DEMO | Not connected to any registry |
| Tenant isolation, ESG | VERIFIED | Application-level; no database row-level security |
| Tenant isolation, Django and dMRV | PARTIAL | C-07, H-12 |
| Audit trail | PARTIAL | C-05 |
| Migrations | VERIFIED | 14 migrations; no drift on PostgreSQL 16 |
| Backup and restore | NOT EVALUATED | No restore drill on record |

## 3. Design for the missing decarbonisation and forecasting engines

Principle: AI may suggest measures and explain results. Every tonne and taka comes from the ledger or a versioned, deterministic model.

### Forecast baseline
- **Input:** approved monthly activity from the ledger, plus production volume when available. Minimum 24 months; below that, the engine declines.
- **Models, in order:** seasonal naive, then regression on production and temperature, then exponential smoothing. A more complex model ships only if it beats seasonal naive.
- **Test:** rolling-origin backtest. Report MASE and the coverage of 80% and 95% intervals.
- **Gate:** MASE below 1.0, and 80% intervals that cover 75–85% of held-out months.

### Measure library
Each measure stores: applicability rule, capital cost range, annual saving in physical units, lifetime, ramp-up, interactions, source and date. Emissions savings are calculated by the accounting engine from the physical saving. A measure without a source cannot enter a scenario.

First set for Bangladesh industry: compressed-air repair, efficient motors, LED lighting, waste-heat recovery, condensing economisers, steam-trap maintenance, rooftop solar, and electric or biomass boilers.

### Abatement cost curve
Marginal cost = (annualised capital + net operating cost) ÷ annual tonnes avoided, using a stated discount rate. The curve is a picture for discussion and **not** a decision rule, because it ignores interactions and lumpy budgets.

### Optimiser
A mixed-integer linear programme: choose measures and start years to meet a target at least cost, or to cut the most within a budget. Constraints cover yearly budget, exclusivity, prerequisites and shutdown windows.

We tested feasibility with SciPy's HiGHS solver on five **illustrative** measures. Each solve took about 7 ms and matched a full enumeration:

| Budget (million BDT) | Optimiser (t/yr) | Picking cheapest first (t/yr) |
|---|---|---|
| 60 | 3,000 | 3,000 |
| 100 | 3,600 | 3,000 |
| 120 | 5,100 | 5,100 |

The middle row shows why a ranked list is not enough. These numbers prove the method and say nothing about any real factory.

### Scenario output
Every scenario shows its assumptions, ranges from low, central and high cases, the factor version, and the label "Planning scenario. Not a reported result." Planned reductions never enter the emissions ledger.

### Anomaly detection
Start with rules: meter reading below the previous one, consumption outside the site's seasonal range, duplicate invoice, and tariff mismatch. Flags go to a person. The term "fraud" is not used.
