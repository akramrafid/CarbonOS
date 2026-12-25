# 23. Hand-over to P10

**P10 has not been started.** The roadmap of P00 calls it "Registry and project integrity": life of a project, workspace for a verifier, checks against double counting, export of a dossier. It needs rules of a national framework, the specification of a registry and an accredited verifier (B-08). None of them is here.

## What P10 can build on

| Need | Use |
|---|---|
| Measured energy of a project, with origin | `meter_views.point_report()`, `balance()`. Each answer names readings, settings, versions and whether it is simulated |
| Two people for a decision | `meter_registry.decide()` and the unique rule in `esg_meter_event` |
| Evidence that a message was not changed | `meter_signature.py`. It proves the sender, not the truth of the measurement |
| Cases for people | `meter_incidents.py` |
| A repeatable source of test data | `meter_simulator.produce()` |
| Speed and load tools | `tests/validation/meter_speed.py`, `meter_reliability.py` |

> **Added by P09-R01:** the up-to-date hand-over is [P09-R01, 16](../p09-r01/16_P10_HANDOFF.md). Rule 10 stays: planted errors and PostgreSQL tests after each change of `meter_*.py`.

## Rules to keep

1. The rules of the [P08 hand-over](../p08/23_PHASE_P09_HANDOFF.md) stay in force.
2. **Simulated stays simulated.** No export, dossier or project may use a simulated reading as evidence. The database refuses it for the ledger; a new table of P10 needs the same rule.
3. Readings are evidence, not emissions. Only the ledger calculates emissions, and a second person approves.
4. Time that was not measured is never filled in and never zero.
5. `PHYSICAL_DEVICES_BLOCKED` changes only after a written decision of the owner on gate G00-C.
6. Meter code opens no connection. A bridge to another protocol is a program of its own that sends to the entrance.
7. The flag rule "unusual" was judged once on its data. **These data are used up.** A new version needs other data ([07](07_FLAG_TEST_PROTOCOL.md)).
8. Limits in [05](05_VERIFICATION_PLAN.md) may only become stricter.
9. A column that points to another table needs an index, if rows of the other table can be removed ([18](18_SECURITY.md)).
10. After a change of `meter_*.py`: `tests/validation/meter_planted.py`, and the tests on PostgreSQL, because SQLite does not check keys between tables here.

## Ready for P10 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P09 pull request green on its last commit | See the pull request | |
| 2 | The owner has decided on the verdict of P09 | Open | Owner |
| 3 | National rules, specification of a registry, accredited verifier (B-08) | Open | Government, verifier |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

## Outside dependencies of P09

| What | Needed for | From |
|---|---|---|
| Confirmation that the old Blynk and OpenWeather values are dead; a look at their usage | G00-B | Holders of the accounts |
| Protection of `main`, secret scanning, push protection | G00-B | Repository administrator |
| A factory with named meters: maker, model, interface, ratios, date of calibration; one gateway; permission to send data out | G00-C | Pilot factory |
| Certificates of a laboratory | Any statement on accuracy | Factory, laboratory |
| 30 days beside the utility's meter and one bill | Comparison with the real world | Factory |
| Recorded real faults | Any statement on finding faults | Factory |
| Electrician or energy auditor, security tester, fluent reader of Bangla | Outside checks | Owner |
| Server, proxy, certificates, storage, rule for old data | G00-D | Owner |
| Decision on rights for single facilities (T13) | Before a second factory of one customer | Owner |
| Decision on who is told about an incident, and how | Notification and checks by a timer | Owner |

## Work left on purpose

| Item | Why |
|---|---|
| MQTT, Modbus, OPC UA | No device names them |
| Checks by a timer, messages to people | Needs addresses and a decision |
| Energy for each piece, comparison of factories | Needs production figures |
| Correction of values by a certificate | Calculated and tested, not applied: no real certificate |
| Division of the table by month, deleting old readings | Not needed for speed; needs a rule of the owner |
| Shared counter for limits | Needed with more than one entrance process |
