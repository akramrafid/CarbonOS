# 09. Security and separation of organizations

## Separation

| Layer | How | Test |
|---|---|---|
| Query | Every query filters by the organization of the sign-in | `test_esg_cross_tenant_sweep`: both new kinds of record number, all addresses, answer 404 |
| Database | Row-level rules of PostgreSQL on both new tables, migration 0019 | Full suite on PostgreSQL 16 |
| Plant | A plant of another organization answers 404 | Sweep |
| Assigned person, evidence document | Must belong to the organization | `test_who_may_do_what` |
| Methods | Nothing is learned across organizations | There is no training |

## What cannot happen

| Danger | Protection |
|---|---|
| A forecast or flag changes the ledger | Neither module writes to a ledger table. Two tests: every ledger row before and after; no ledger file imports the new modules |
| A forecast in a report | Reports do not know the new tables |
| Values from a bill reading, a draft or the Copilot in a forecast | Only approved records are read; tested with unapproved ones of absurd size |
| Somebody closes a flag about their own record | Refused |
| A made-up forecast is saved | The service calculates it again; the browser sends only the question and the hash of the data |
| A saved forecast is changed later | Triggers in both databases |
| Eight requests at once | One row, tested on PostgreSQL |
| Overload | The rate limit for calculations also covers forecast, saving, check and review |
| Untested code | The hash check, [08](08_MODEL_GOVERNANCE_AND_REGISTRY.md) |

## Outside services

**None.** No language model, no cloud, no training elsewhere, no analytics. No secret was added. The public data were downloaded once and are stored in the repository.

## Error messages

Codes without library text. A foreign number and one that does not exist answer the same.

## A finding in the tests

The first full run on PostgreSQL failed in 11 places in an older test. That test plays the owner of the database, who removes all protection and changes history, to show that the hash chain notices. The new table uses the same protection function, so the test could not remove it. The test now lifts the protection of the new table too (`ad43d4d`). The product was not affected: going back below 0019 removes the new tables first.

## Limits

- **No outside penetration test.** The author of the code wrote all tests.
- The owner of the database can remove the triggers. This is known since P01.
- Roles of the database on a real server are untested (open from P02).
- Consumption by month can reveal how much a factory produces. Whoever may read the ledger may read forecasts; there is no finer permission.

## Exposed keys (P01)

**The OpenWeather and Blynk keys in the public history remain compromised** until they are replaced and the old ones are confirmed dead. P05 did not touch or use them.
