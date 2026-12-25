# 19. Faults on purpose, and internal verification

Everything here was written by the same author as the software. It is **internal verification**, not an outside check. The limits come from [05](05_VERIFICATION_PLAN.md) and were fixed before the first line of code.

## Delivery when things break

`tests/validation/meter_reliability.py faults`, PostgreSQL 16, one computer. [Numbers](evidence/delivery-with-faults.json).

| | |
|---|---|
| Sent | 100,000 different readings in 600 messages; 150 of the messages twice; mixed order; several at a time |
| Broken on purpose | The service killed 5 times without warning, the database stopped 3 times |
| Attempts | 1,395 for 750 answers: 323 without any answer, 237 answered "try again" |
| **Readings lost after a confirmation** | **0** (limit 0) |
| **Stored twice** | **0** (limit 0) |
| Wrong value | 0 |

This is the second run. In the first, with the same result, the test database did not wait for the disk (`fsync` off); it was repeated with the normal setting. **Not covered:** loss of electricity and a broken disk. Programs died here, the computer did not.

Also tested: eight messages with the same readings at the same moment (stored once), readings out of order, a clock that is wrong, a gateway that is silent.

## One day without a connection

A gateway without a connection for 24 hours has 288,000 readings (200 points, one a minute) in 288 messages. Sent one after another over one connection: **all stored after 53 seconds** (limit 30 minutes). That was measured without the limit for messages. With 240 messages a minute, as in service, it takes at least 1.2 minutes. [Numbers](evidence/one-day-backlog.json).

## Planted errors in the code

`tests/validation/meter_planted.py` changes one line in a copy of the program and looks whether a test notices it: in the calculation (24), the rules (10), the register (7), the entrance (8), the ledger, comparisons and incidents (11).

**60 of 60 noticed.** [List](evidence/planted-errors.txt).

The first run noticed 58. Two tests were missing: a second value for a reading that was kept quiet, and an incident that came back after a person had decided. They were added, and all 60 were tried again with the result above.

## Mutation testing

A tool (mutmut 3.8.0) changes every line of three files automatically. CI fails below 80 %.

| File | Changes noticed |
|---|---|
| Energy (`meter_energy.py`) | **88.28 %** |
| Quality (`meter_quality.py`) | **90.30 %** |
| Flags (`meter_flags.py`) | **84.78 %** |

From [CI](https://github.com/akramrafid/CarbonOS/actions/runs/51754328861). The six accounting files stay between 92.78 and 98.98 %. The changes that nobody noticed are kept with the run as a list; they were not examined one by one.

## Second program and known answers

[12](12_ENERGY_ANALYTICS.md): 1,000 random series, examples by hand, and the invented factory with its known truth.

## Flags on real data

Seven of nine cases missed the limits: [07](07_FLAG_TEST_PROTOCOL.md). The rule is experimental, off by default and opens no incident. The nine results were produced once and are not repeated.
