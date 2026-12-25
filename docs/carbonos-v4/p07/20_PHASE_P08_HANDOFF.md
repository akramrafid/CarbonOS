# 20. Hand-over to P08

**P08 has not been started.** This document does not define it; the owner does.

## What can be built on

| Need | Use |
|---|---|
| A new source or requirement | An entry in `compliance_sources.json` and `compliance_requirements.json`, with provision, page and both languages. Tests refuse an entry without them |
| A new version of a standard | A new framework with its dates. The old one keeps its end |
| State of one framework | `/api/esg/compliance/frameworks/{id}?period_id=` |
| Embedded emissions, footprint | `cbam.calculate()`, `footprint.calculate()`. No database, no clock |
| Data from another organization | The relationship in `supplier_service`, and the rules in `tenancy.py` |
| Export | `compliance_service.export()` |

## Rules to keep

1. The rules of the [P06 hand-over](../p06/18_PHASE_P07_HANDOFF.md) stay in force. The two files of P05 with fixed hashes are unchanged.
2. A requirement counts only if somebody has read its published text. Otherwise "Source not verified".
3. "Supported" never means "complies". No percentage, no seal.
4. A duty names whom it binds.
5. A claim of a supplier enters the ledger only as a draft.
6. No access to another organization without an active relationship. New exceptions go into `tenancy.py`, into a migration and into the tests with the database role.
7. No calculation without a source. The answer is then NOT CALCULABLE with the name of the field.
8. A package shows its open points first.
9. After every change of `cbam.py`, `footprint.py`, `compliance_engine.py` or `supplier_checks.py`: run [compliance_reference.py](../../../tests/validation/compliance_reference.py) and [compliance_planted.py](../../../tests/validation/compliance_planted.py).
10. No official filing without a decision of the owner, an authorised person and a tested format.

## Ready for P08 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P07 pull request green on its last commit | See the pull request | |
| 2 | The owner has decided on the verdict of P07 | Open | Owner |
| 3 | Exposed keys of P01 replaced | Open | Account holders |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

Not needed to start, but without them P08 inherits the limits: the nine conditions in [19](19_P07_ACCEPTANCE_REPORT.md).

## Regular work

| When | What |
|---|---|
| Before each reporting season | Look for new versions of all sources; enter them as a new source version |
| Each January | Mark-up and default values of CBAM; annexes may be corrected during the year, as in July 2026 |
| 2027 | First CBAM declarations for 2026: check the final format of the operator's report |

## Work left on purpose

| Item | Why |
|---|---|
| Full IFRS S2 and S1 | Needs access to the texts |
| ESRS, SEC, other countries | Not asked for |
| Emissions by gas | Needs factors by gas; a change of the ledger with its own review |
| Official electronic formats | Need access and a test with the receiving side |
| E-mails to suppliers, reminders | No mail service approved |
| Finding a purchase that is counted by spend and by supplier figure | Needs a common list of goods |
| CBAM: ammonia with by-products, tables of single countries, free allocation | Rules or data not included |
| Full product footprint | Needs a study and a practitioner |
