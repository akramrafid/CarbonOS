# 06. P09-R00: the five old faults, corrected

The audit in [01](01_BASELINE_AND_CODE_AUDIT.md) found five faults (F1 to F5) in code that was there before P09. The owner asked for all five to be corrected before any new feature. Each one has a test that fails on the old code.

| Fault | Before | Now | Tests |
|---|---|---|---|
| **A** (F1) Hand-entered air readings | 9,999 °C, −50 % humidity and infinity were stored. "Not a number" ended in error 500. One infinite value broke the history of that person and of the staff | Finite number, range, unit and time with zone are required. The answer names a reason for each field. What was refused is kept for the staff and is part of no history. Old impossible rows are left out, their number stands in a header | `backend/farmers_ai/tests.py` |
| **B** (F2) Time zone | 12:00+06:00 was stored as 12:00 UTC, six hours too late | A time without a zone is refused. Others are converted to UTC and also kept as they were sent. Night, calibration dates and days follow the time of the factory | `test_esg_p09_solar_readings`, `test_esg_p09_boundaries` |
| **C** (F3) Overlaps | The same instant in two zones and partly shared intervals were stored twice | The same batch again has no effect. Other content or a partly shared time is refused, and nothing of that batch is stored. A trigger in SQLite and PostgreSQL refuses it too, for every writer | `test_esg_p09_solar_readings` |
| **D** (F4) Signature | The text "not-a-signature" was stored as a device signature | The field is refused with a reason, because this entrance cannot check it. Every reading there is `UNVERIFIED`. A signature that is really checked is defined below | `test_esg_p09_solar_readings`, `test_esg_p09_signature` |
| **E** (F5) Bill and sub-meter | Bill 12,000 kWh and a meter behind it 5,000 kWh gave **8,500 kg** | The second meter is refused: **6,000 kg** | `test_esg_p09_boundaries` |

## E: who decides whether two meters are one supply

The ledger cannot see how meters are wired. It used to add two meters with different names. Now it asks:

| Situation | Answer |
|---|---|
| Another meter, same facility, same supply (electricity, gas, bought steam or heat), at least one shared day | Refused (409, code `OTHER_METER_SAME_DAYS`). The bill stays, the other reading is a comparison |
| A person states that the meter has its own connection to the supplier | Accepted. The statement is stored with the record and in the audit trail |
| Several meters on one bill | Accepted without a question: they are charged one beside the other |
| Own generation, exported electricity, quantity 0 | No clash |
| Approval, when another meter was approved in the meantime | Refused, also when two people approve at the same moment |
| Two approved records from before this rule | Total unchanged, but the period cannot be locked until a person has replaced one of them (`METERS_NOT_EXPLAINED`) |

The statement is only as true as the person who makes it. The tree of meters of P09 checks it a second time where the wiring is recorded.

**No stored value, total, hash or locked report changes.** Two empty columns were added (migration 0023).

## Old records

`scripts/inspect_old_readings.py` lists readings a person should look at: overlaps, generation at night in Bangladesh, the same value six hours later, impossible air values. It opens the database for reading only. It cannot say which zone an old time was in, because that was thrown away. The database of this development machine holds neither table. **No production database was looked at.**

Old overlapping intervals stay as they are. In the sum of generated electricity a shared time now counts once, and the rest is shown as excluded.

## D: the protocol for signed batches

Written down in `inference/esg_rag/meter_signature.py`. A gateway signs five lines with Ed25519: name of the protocol, key, batch number, time of sending, SHA-256 of the content.

| Case | Answer |
|---|---|
| Content, number, time or key changed | `BAD_SIGNATURE` |
| Not a signature at all | `MALFORMED` |
| Key not registered | `UNKNOWN_KEY` |
| Sent more than 10 minutes ago or ahead | `OUTSIDE_TIME_WINDOW` |
| The very same signature again | `REPLAYED` |

A fixed example with a made-up key gives the same signature in OpenSSL 3, a program written by others. A valid signature shows who sent the bytes. It does **not** show that the meter measures correctly or exists: a simulated device that signs stays `SIMULATED`.

## What changed in older tests

Eight calls in three test modules used a second meter only to have a second record. They now carry the statement. One test expected the fault itself (a sub-meter accepted beside the bill) and now expects the refusal. No test was removed or switched off.

## Result

| Run on the development machine | Result |
|---|---|
| All ESG tests, SQLite | 1,009 run, 0 failed |
| All ESG tests, PostgreSQL 16 | 1,009 run. First run: 2 failed in `test_esg_p02_concurrency`, because these tests enter several meters on purpose. With the statement added, both pass. Without it, exactly one meter for each month was approved under full load, as the new rule demands |
| A fault made by this correction itself | Approving a record now takes the lock of the organization first. Rejecting still took the record first, so an approval and a rejection at the same moment could wait for each other. PostgreSQL then ended one of them with an error. It appeared in 6 of 12 repetitions of `test_two_reviewers_give_one_decision`. Both now take the locks in the same order: 20 repetitions of the whole module, 0 failed |
| Satellite tests, isolation, access, ownership of tables | 95 run in 22 modules, 0 failed |
| Django | 18 run, 0 failed |
| JavaScript | 221 run, 0 failed |
| Browser: ledger and bill, both languages | 11 run, 0 failed |

The same commands run again in CI for the last commit of P09.

R00 is **passed** for the isolated software. It says nothing about real devices.
