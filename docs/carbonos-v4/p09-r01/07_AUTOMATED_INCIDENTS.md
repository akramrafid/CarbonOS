# 07. Checks by a timer

A process of its own (`python -m esg_rag.meter_watch`) looks at each facility whose timer is switched on. **It opens incidents about simulated meters in a demonstration workspace only**, and only with the fixed rules. The experimental rule is not among them, and a test makes sure of it.

| Demand of the brief | How it is met |
|---|---|
| Intervals | Chosen for each facility; the rhythm stays, missed times are not made up for, because a look covers the last seven days |
| Repeated without harm, no duplicates | A look, its incidents, its notices and its record are one transaction. A due time is finished once, whoever is faster |
| State that lasts, restart | The table is the queue. A process that dies gives its place free after five minutes, and the gap is written down |
| Failures are seen | "Off", "On", "Checking", "Nobody came", "Failing", with the reason and the next attempt. After failures the wait grows, up to six hours |
| History | Every look has a record that cannot be changed |
| Quiet times | One notice for the same meter and rule, then quiet for a chosen time. The incident is recorded all the same, and what was held back is shown |
| Limits on resources | One minute for a look, one facility at a time, one bad facility does not stop the others |
| Organizations stay apart | The process sees which facility is due and nothing else, and enters one organization and one facility for each look |

## Notices

There is one receiver: **a file on the same computer**. Mail, messages, calls and web addresses do not exist in the program. A new receiver needs new code and a migration, not a setting. After a crash a notice can be written twice, with the same number.

## Tests

24 tests in `test_esg_p09_watch.py`, 5 in `test_esg_p09_stop.py`, 1 in the adversarial tests, 1 in the browser; on both databases where that is possible.

| Attempt | Result |
|---|---|
| Many processes at the same time (PostgreSQL) | Each due time finished once |
| `kill -9` in the middle of a look | Nothing half-written; the next process takes over and records the gap |
| Database connection cut in the middle of a look | Nothing written, one failure recorded, the next look succeeds |
| Stop signal at any instant, thousands of times | The process ends; an orderly stop is no failure |
| A worker that was too slow comes back | It can no longer finish |
| Receiver does not answer | Five attempts, then "could not be written" |

## Limits

- Not released for real meters. That is a decision of the owner (gate G00-C).
- Somebody has to start the process on a server and watch it. If nobody does, the page says "Nobody came".
- Incidents are not sent to anybody. Who does not open the page does not learn of them.
