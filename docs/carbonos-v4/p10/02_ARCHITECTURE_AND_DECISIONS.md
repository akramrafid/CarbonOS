# 02. Architecture and decisions

## The brief and the roadmap together

The roadmap of P00 stays the authority. The brief asks for more, and in three points the roadmap is stricter. The stricter rule counts.

| Question | Brief | Roadmap | Built |
|---|---|---|---|
| "Issued" | Record issuance from outside | No code path creates a serial number or a status "issued" | There is no such status. Numbers of a registry are typed in by a person, with the registry's document, and confirmed by a second person |
| Decision of a verifier | Internal review is not verification | Signed by an identity outside the developer's organization | A reviewer works in an own organization and sees one frozen file. The database refuses an opinion from inside |
| Test answers of a registry | Simulated stays apart | A test answer cannot be stored as real | An example workspace can hold simulated units only, a real one recorded units only. The database checks it |
| Connection to a registry | No unauthorized connection | Only for a registry with a published interface | **Not built.** No registry was named, and the national one does not exist yet (B-08) |

## Parts

| Part | Task |
|---|---|
| `carbon_rules.json`, `carbon_rules.py` | Methods with version, dates and source; assessment of a project against them; additionality; permanence. Pure functions |
| `carbon_integrity.py` | Number ranges, periods, outlines, repeated evidence, references, claims. Pure functions |
| `carbon_market.py` | Units, currencies, scenarios, sensitivity. Pure functions, no prices |
| `carbon_tables.py`, migration 0027 | Seven tables |
| `carbon_service.py` | Projects, records, reviews, stages, files for reviewers |
| `carbon_evidence.py` | Fetches a record of another section with its origin and its fingerprint |
| `carbon_ledger.py` | Units recorded from outside, and what happened to them |
| `carbon_router.py` | Addresses under `/api/esg/carbon` |
| `carbon_demo.py` | The invented example |

## Decisions

| # | Decision | Why |
|---|---|---|
| D1 | Records are versions that nobody can change. A new version is a new row, with a fingerprint | As in P07 and P08 |
| D2 | Serial numbers are **ranges**. Two entries clash when their ranges overlap, not only when the text is equal | Registries give blocks and allow part of a block to be retired |
| D3 | The database refuses overlapping ranges, not only the service | Two requests at the same time both see "free" |
| D4 | No amount of reductions or removals is calculated | No method in force has its inputs here. P08 decided the same |
| D5 | The assessment never says "eligible" or "additional" | A program sees statements, not the truth behind them |
| D6 | Methods whose text was not read lead to "needs a specialist" | A title is no basis for a check |
| D7 | No prices are delivered | No free source with a clear licence was found |
| D8 | The invented project is loaded by a button | The start of the seven-minute demonstration stays as it is |
| D9 | No new package | Nothing needed one |
