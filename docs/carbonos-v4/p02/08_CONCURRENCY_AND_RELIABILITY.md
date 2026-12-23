# 08. Many people at once

## The rule

Every write that can change a report first takes a lock for its organisation, then reads the state again, then decides. Two organisations never wait for each other. Reading never waits.

Code: `_serialize` and `_fresh` in [`ledger.py`](../../../inference/esg_rag/ledger.py). The database adds unique rules for what must exist only once.

## Tests

16 tests send requests at the same moment to PostgreSQL. After each test, the audit chain of the organisation must still be whole.

| At the same moment | Must hold afterwards |
|---|---|
| The same meter and month entered several times | One record |
| One meter entered as bought and as own supply | One of the two |
| The same request sent twice | One record, the same answer |
| Two reviewers decide one record | One decision |
| An edit and an approval | An approved record is never edited |
| Two corrections of one record | One counts |
| Two people lock one period | One report |
| New records while a period is being locked | Nothing slips in |
| Ownership, factor or record changes beside a lock | An outdated calculation is never locked |
| A factor is replaced while calculations run | Each calculation uses one version throughout |
| Overlapping ownership entries | One |
| Two restatement requests, two decisions | One of each |
| Two versions or two decisions of a factor | One of each |
| A Scope 3 record sent twice | One |
| Two base-year decisions | One |
| Eight people enter, submit, approve and calculate | 24 of 24 meter months, no duplicate, total equal to the approved records |

**Do these tests find anything?** Without the lock, 9 of the 16 fail. With it, 25 runs in a row passed.

## Repeated requests

A request with the same key and the same content returns the first record. The same key with other content is refused (409).

## Large periods

One period with 10,000 records on PostgreSQL, compared with P01: see [12](12_PERFORMANCE_AND_TEST_RESULTS.md). Coverage and reading became faster; calculating takes 10 to 30 % longer.

## Limits

- Writes in one organisation take turns. That is safe and simple, and enough for the sizes measured. Very many writers in one organisation would wait for each other.
- SQLite has one writer at a time. The concurrency tests need PostgreSQL and are skipped there.
- New demonstration sessions are created one after the other, in about one second each (0.75 s in P01).
