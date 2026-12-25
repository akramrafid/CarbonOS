# 12. Security and rules for the data

## Separation of organizations

| Layer | How | Test |
|---|---|---|
| Query | Every query filters by the organization of the sign-in | `test_esg_cross_tenant_sweep`: every new address with a foreign plan, period and plant answers 404 |
| Database | Row-level rules of PostgreSQL on both new tables, migration 0020 | Full suite on PostgreSQL 16 |
| Kept combinations | The key holds the organization, the base year and every assumption | `kept_combinations_never_answer_for_other_assumptions`, `another_organization_sees_nothing` |

## Who may do what

| Role | Read, calculate, export | Save a version | Review |
|---|---|---|---|
| Owner, administrator | Yes | Yes | Yes, **not their own version** |
| Contributor | Yes | Yes | No |
| Auditor, controller, outside reviewer | Yes | No | Yes |
| Viewer | Yes | No | No |

The roles are those of the ledger; P06 added none. A database rule also refuses a review by the author.

## What cannot happen

| Danger | Protection |
|---|---|
| A plan changes the ledger or a locked report | No ledger table is written. A test compares every ledger row and the report before and after |
| A scenario total appears in an inventory export | The exports do not know the tables; a test searches them |
| Somebody takes an exported plan for a report | First line `CARBONOS_PLANNING_SCENARIO`, `PLANNING_ONLY` and the notice; a shape of its own |
| Figures from the browser are saved | The service works them out again. The browser sends only assumptions and the hash it was shown; if they differ, saving is refused |
| An old decision is changed silently | Versions and reviews are append-only: triggers in both databases, tested against update and delete |
| Somebody changes a stored version in the database | The content hash no longer fits; "Check again" says so |
| Two people save at once | One gets the next version, the other a conflict with the newest version number |
| The base year was restated later | Old versions show it; their figures stay |
| A forecast enters a plan | The Studio may read only `climate_series`; a test lists the modules it uses |
| An endless calculation | Limits of size ([05](05_OPTIMIZATION_MATHEMATICS.md)), 180 plans and 60 what-if questions a minute for one person |
| Formulas in the CSV | The writer of the ledger, which defuses them |
| Endless or not-a-number values | Refused by type and range before the calculation |

## What a version contains

Name, note, base year with its hashes, every assumption with class, source and date, the result, its cases, the versions of library, model and solver, author and time. From these the plan can be worked out again and compared byte for byte.

**With a newer library or model "Check again" reports a difference in the version, not a fault.** The old figures stay as they were saved.

## Outside services

None. No language model, no price service, no weather service, no analytics. No secret was added. The calculation works without a network.

## Rules for assumptions

1. No value without class and source.
2. Illustrative values are marked in the page, the document and the exports.
3. The class is a statement of the person who enters it. The review by a second person is the only check of it.
4. Costs and offers can be confidential. **Whoever may read the ledger may read plans**; there is no finer permission yet.

## Limits

- No outside penetration test. The author of the code wrote all tests.
- The owner of the database can remove the triggers, known since P01.
- Database roles on a real server are untested (open from P02).

## Exposed keys (P01)

**The OpenWeather and Blynk keys in the public history remain compromised** until they are replaced and the old ones are confirmed dead. P06 did not touch or use them.
