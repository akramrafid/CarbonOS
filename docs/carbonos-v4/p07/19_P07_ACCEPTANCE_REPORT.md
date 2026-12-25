# 19. P07 acceptance report

## Verdict: **CONDITIONAL PASS**

The software is built and tested: registry, readiness, supplier exchange, CBAM data, product footprint, packages. **No lawyer, reporting practitioner, verifier or real supplier has used or checked it.** For any statement that a real company meets a law or standard the state is **NOT EVALUATED**; for real CBAM data, real product footprints and official filings it is **BLOCKED**.

| Gate | Result | Why |
|---|---|---|
| Engineering | **Pass** | All suites, see [18](18_FULL_REGRESSION_AND_CI.md) |
| Method | **Conditional** | 12 cases by hand and 3,000 random ones agree in a second program; 577 default values read twice; 31 of 31 planted errors noticed ([15](15_INDEPENDENT_NUMERICAL_VERIFICATION.md)). No outside review |
| Regulatory content | **Conditional** | 60 of 77 requirements rest on a text that was read, by a non-lawyer. 17 are marked "not verified" |
| Product | **Conditional** | Both languages, keyboard and phone tested. No fluent Bangla reader, no real screen reader, no independent design approval |
| Security | **Pass in the tests** | No leak between organizations, also below the service in PostgreSQL. No outside penetration test |
| Real use | **BLOCKED** | No factory, no supplier, no consent, no approved grid factor, no practitioner |

**Earlier phases:**

| Phase | Verdict | P07 changes it? |
|---|---|---|
| P01 | **BLOCKED** | No. The exposed OpenWeather and Blynk keys count as compromised until they are replaced and the old ones are confirmed dead |
| P02 to P06 | **CONDITIONAL PASS** | No |

The Copilot stays experimental and has not met the target for unsupported answers. Forecasts are not validated on factories in Bangladesh. Plans for measures are illustrative.

CarbonOS is not fully accepted, not ready for production and not assured by anybody outside. **Nothing was merged, deployed, bought or submitted.** Only the owner can give the final acceptance.

## The specification, point by point

| Engine | State | Evidence |
|---|---|---|
| A. Sources with versions, dates, hash, approval by two people | Met. 21 of 25 read; 1 only as overview; 3 not available | [02](02_REGULATORY_SOURCE_REGISTRY.md) |
| B. GRI 2016 and 2025 by date | Met for the disclosures listed. "In accordance" not offered | [03](03_GRI_DISCLOSURE_ENGINE.md) |
| C. IFRS S2 with the amendments of December 2025 | **Partly.** The frame works; 7 areas of each version are not verified | [04](04_IFRS_S2_DISCLOSURE_ENGINE.md) |
| D. Bangladesh, whom each rule binds | Met for the Act, Rules and circulars read. SREDA, NDC and grid letter unverified, factor not active | [05](05_BANGLADESH_REGULATORY_APPLICABILITY.md) |
| E. CBAM data with refusals | Met for the goods listed. Not a declaration; official format not tested | [06](06_CBAM_EXPORTER_DATA_ENGINE.md) |
| F. Supplier network | Met | [07](07_SUPPLIER_NETWORK_ARCHITECTURE.md), [12](12_SECURITY_PRIVACY_AND_TENANT_ISOLATION.md) |
| G. Supplier data as proposals for Scope 3 | Met. One kind of double counting is not found automatically | [08](08_SUPPLIER_EVIDENCE_AND_SCOPE3.md) |
| H. Product footprint, foundation | Met as a foundation. No ISO 14067 | [09](09_PRODUCT_CARBON_FOOTPRINT_FOUNDATION.md) |
| I. Higg FEM | Own checklist only. Connection **BLOCKED**: no licence, no format | [10](10_HIGG_FEM_INTEROPERABILITY.md) |
| J. Gaps by rules, eight classes | Met | [11](11_COMPLIANCE_GAP_AND_READINESS.md) |
| Interface in two languages | Met | [13](13_PREMIUM_FRONTEND_AND_VISUAL_QA.md) |
| Packages and exports | Met | [14](14_REPORT_EXPORT_AND_PROVENANCE.md) |
| Speed measured | Met; largest element on a slow phone after 2.6 s instead of 2.5 s | [16](16_PERFORMANCE_AND_RELIABILITY.md) |
| Demonstration, ten steps, without a network | Met | [17](17_PM_DEMONSTRATION.md) |
| Earlier guarantees | Met | [18](18_FULL_REGRESSION_AND_CI.md) |

## Conditions of P07

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | A lawyer in Bangladesh checks the entries for the Act, the Rules and the circulars | Owner | "Not checked by a lawyer" stands on the page |
| 2 | A GRI and IFRS practitioner checks the mapping, with access to the full IFRS S2 | Owner | 14 requirements stay "not verified" |
| 3 | A CBAM specialist or accredited verifier checks method and one real installation | Owner, exporter | Supporting data only |
| 4 | A footprint practitioner checks one product with a real production register | Owner, factory | A foundation |
| 5 | Two real organizations test the exchange with consent and their own data agreement | Owner, buyer, supplier | Demonstration only |
| 6 | Official texts for SREDA, NDC 3.0 and the grid letter; approval of the factor by two people | Owner | Unverified, inactive |
| 7 | Decision and licence, if a connection to Worldly is wanted | Owner | None |
| 8 | Fluent review of the new Bangla texts | Reviewer | In use, marked here as unreviewed |
| 9 | A real screen reader, real phones, a projector | Tester, presenter | NOT EVALUATED |

## Known limits

- The list of requirements is a selection. Something that is not listed can still be a duty.
- "Supported" says that information is present and was looked at, not that it is good enough.
- Emissions by gas are not available, so Scope 1 disclosures stay blocked.
- Goods described with other words, or counted by spend as well, are not recognised as the same.
- No program looks for new versions of the sources.
- Tests, second program and visual review are by the author of the changes.
- On SQLite only the service separates organizations; the second layer needs PostgreSQL.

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

## Open from P06

| # | Condition | Who | Until then |
|---|---|---|---|
| 1 | Site survey of a real factory, with consent | Owner, pilot factory | Plans are a demonstration |
| 2 | Offers, tariffs and lifetimes with dates | Owner, suppliers | Every invented value is marked illustrative |
| 3 | An outside engineer checks library, model and one plan | Owner | Not reviewed by an outside engineer |
| 4 | Somebody with the full IPMVP text checks the plan for measurement | Owner | A proposal |
| 5 | Fluent review, a real screen reader, real phones, a projector | Reviewer, tester | NOT EVALUATED |

## Order of merging

PR 10, 11, 12, 13, 14, 15, 16, then 17, and only when the owner decides.
