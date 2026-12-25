# Applicability matrix of the fictional company

Written by [make_evidence.py](make_evidence.py) after the ten steps of the demonstration. Fictional data. A class says what this workspace holds; it never says that a rule is met.

## gri-universal-2021

Timing: IN_FORCE (counts from: PUBLICATION, date 2027-03-31, in force from 2023-01-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| gri-2-org | APPLICABLE | PARTLY_SUPPORTED | ADD_ENTRY | entry:org_details |
| gri-3-1 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:topics_process |
| gri-3-2 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:topics_list |
| gri-3-3 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:topic_management |
| gri-1-index | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:content_index |

## gri-climate-2025

Timing: IN_FORCE (counts from: PUBLICATION, date 2027-03-31, in force from 2027-01-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| gri-102-1 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:plan, entry:targets |
| gri-102-2 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:adaptation |
| gri-102-3 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:people |
| gri-102-4 | APPLICABLE | MISSING_EVIDENCE | RUN_CALCULATION | ledger:base_year, entry:targets |
| gri-102-5 | APPLICABLE | CALCULATION_BLOCKED | FIX_CALCULATION | ledger:scope1, ledger:gases, ledger:base_year, entry:biogenic |
| gri-102-6 | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:scope2_location, ledger:scope2_market, ledger:base_year, entry:biogenic |
| gri-102-7 | APPLICABLE | PARTLY_SUPPORTED | RUN_CALCULATION | ledger:base_year |
| gri-102-8 | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:scope1, ledger:scope2_location, entry:denominator |
| gri-102-9 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:removals |
| gri-102-10 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:credits |
| gri-103-1 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:policy |
| gri-103-2 | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:energy, entry:instruments |
| gri-103-3 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:valuechain_energy |
| gri-103-4 | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:energy, entry:denominator |
| gri-103-5 | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:energy, entry:reductions |

## gri-climate-2016

Timing: ENDED (counts from: PUBLICATION, date 2027-03-31, in force from 2018-07-01 to 2026-12-31)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| gri-305-1 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:scope1, ledger:gases, ledger:base_year, entry:biogenic |
| gri-305-2 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:scope2_location, ledger:scope2_market, ledger:base_year |
| gri-305-3 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:base_year, entry:scope3_basis |
| gri-305-4 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:scope1, ledger:scope2_location, entry:denominator |
| gri-305-5 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:base_year, entry:reductions |
| gri-302-1 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:energy |
| gri-302-2 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:valuechain_energy |
| gri-302-3 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:energy, entry:denominator |
| gri-302-4 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:energy, entry:reductions |
| gri-302-5 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:reductions |

## gri-air-2016

Timing: IN_FORCE (counts from: PUBLICATION, date 2027-03-31, in force from 2018-07-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| gri-305-6 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:ods |
| gri-305-7 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:air |

## ifrs-s2-2023

Timing: IN_FORCE (counts from: PERIOD_START, date 2025-07-01, in force from 2024-01-01 to 2026-12-31)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| ifrs23-gov | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:governance |
| ifrs23-strategy | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:strategy, entry:materiality |
| ifrs23-resilience | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:resilience |
| ifrs23-financial | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:financial |
| ifrs23-risk | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:risk_process |
| ifrs23-targets | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:targets |
| ifrs23-comparatives | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:comparatives, entry:relief |
| ifrs23-29a-1 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:scope1, ledger:scope2_location |
| ifrs23-29a-2 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:gases |
| ifrs23-29a-6 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:scope3_basis, entry:financed |

## ifrs-s2-2025

Timing: EARLY_USE (counts from: PERIOD_START, date 2025-07-01, in force from 2027-01-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| ifrs25-gov | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:governance |
| ifrs25-strategy | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:strategy, entry:materiality |
| ifrs25-resilience | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:resilience |
| ifrs25-financial | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:financial |
| ifrs25-risk | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:risk_process |
| ifrs25-targets | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:targets |
| ifrs25-comparatives | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:comparatives, entry:relief |
| ifrs25-29a-1 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:scope1, ledger:scope2_location |
| ifrs25-29a-2 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | ledger:gases, entry:relief |
| ifrs25-29a-6 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:scope3_basis, entry:financed |
| ifrs25-29abc | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:derivatives |

## bd-2023

Timing: IN_FORCE (counts from: PERIOD_END, date 2026-06-30, in force from 2023-03-05 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| bd-eca-12 | APPLICABLE | MISSING_EVIDENCE | ADD_EVIDENCE | document:environmental_compliance |
| bd-ecr-5 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:category |
| bd-ecr-20 | APPLICABLE | MISSING_EVIDENCE | ADD_EVIDENCE | document:environmental_compliance, entry:renewal |
| bd-ecr-32 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:effluent |
| bd-ecr-33 | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:etp |
| bd-bb-06 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:governance, entry:strategy, entry:risk_process, entry:financed |
| bd-bb-01 | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:risk_process |
| bd-lender | UNDETERMINED | HUMAN_INTERPRETATION | ANSWER_PROFILE | ledger:scope1, ledger:scope2_location, entry:bank_request |
| bd-sreda | UNDETERMINED | SOURCE_NOT_VERIFIED | CHECK_SOURCE | ledger:energy |
| bd-ndc | UNDETERMINED | SOURCE_NOT_VERIFIED | CHECK_SOURCE | - |
| bd-grid | UNDETERMINED | SOURCE_NOT_VERIFIED | CHECK_SOURCE | ledger:approved_grid_factor |

## eu-cbam-2026

Timing: IN_FORCE (counts from: PERIOD_END, date 2026-06-30, in force from 2026-01-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| cbam-scope | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:cn |
| cbam-emissions | NOT_APPLICABLE | NOT_APPLICABLE | NONE | record:CBAM |
| cbam-verify | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:verifier |
| cbam-declare | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:importer |
| cbam-deminimis | NOT_APPLICABLE | NOT_APPLICABLE | NONE | entry:importer |

## higg-ready-1

Timing: IN_FORCE (counts from: PERIOD_END, date 2026-06-30, in force from 2026-01-01 to -)

| Requirement | Applies | Class | Next step | Missing |
|---|---|---|---|---|
| higg-ems | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:ems, document:environmental_compliance |
| higg-energy | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:energy |
| higg-ghg | APPLICABLE | PARTLY_SUPPORTED | COMPLETE_RECORDS | ledger:scope1, ledger:scope2_location |
| higg-water | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:water |
| higg-wastewater | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:wastewater |
| higg-air | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:air |
| higg-waste | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:waste |
| higg-chemicals | APPLICABLE | MISSING_EVIDENCE | ADD_ENTRY | entry:chemicals |
