# 03. Acceptance plan, written before the code

**Written on 25 December 2026, before any code of P10 existed.** The commit of this page is the proof. From here on a limit may become stricter, never easier. A limit that is missed is reported as missed.

## Limits that decide

| # | Requirement | Limit |
|---|---|---|
| R1 | No code path creates a serial number or a status "issued" (roadmap) | 0 places in the program; 0 answers of any address that hold a number nobody typed |
| R2 | A reviewer's decision comes from an identity outside the organization of the project (roadmap) | Refused by service **and** database when it comes from inside, 100 % |
| R3 | A test or simulated answer cannot be stored as real (roadmap) | 0 successes, by service and by direct database access |
| C1 | Same or overlapping numbers recorded twice | 0 successes, 40 at the same time, on PostgreSQL |
| C2 | The same units retired, cancelled or handed over twice | 0 successes, 40 at the same time, on PostgreSQL |
| C3 | The same request sent again | One entry, the same answer |
| C4 | Sum of what remains and what was used equals the recorded quantity | Exact in 10,000 random sequences |
| C5 | Steps that the rules do not allow | 0 successes over every pair of stages |
| M1 | Assessment against a second program, written separately from the published rules | The same answer in 5,000 random cases |
| M2 | An answer "Applicable" while evidence is missing, or while the method is not in force or was not read | 0 |
| M3 | "Additional" or "eligible" as an answer of the program | 0 |
| M4 | A questionnaire without accepted evidence passes the additionality step | 0 |
| M5 | Conversion of units and currencies, scenario values | Equal to the second program within 1 in 1,000,000,000 |
| E1 | Simulated, unapproved or forecast record counted as project evidence | 0 successes |
| E2 | Every figure of a monitoring report leads to its source record, and a changed source is noticed | 100 % |
| E3 | Changed content of a stored file or record is noticed | 100 % of planted changes |
| S1 | Access across organizations, all new addresses and tables | 0 |
| S2 | Access to another facility by a person who is limited to one | 0 |
| S3 | The same person proposes and confirms | 0 |
| S4 | Changing or deleting a record, an entry or an event in the database | 0 |
| S5 | Exact place of a protected project shown to a person who may only read | 0 |
| T1 | Share of planted program errors that the tests notice, for each of the three calculating modules | At least 80 % (mutation score), and 100 % of the errors planted by hand |
| P1 | List of projects with 1,000 projects | 95 % below 300 ms |
| P2 | One project with 500 pieces of evidence | 95 % below 500 ms |
| P3 | One entry in the ledger with 10,000 entries present | 95 % below 250 ms |
| P4 | Export of a file with 500 pieces of evidence | Below 3 s |
| P5 | Largest element on a slow phone | 2.5 s, shift 0.1 |
| P6 | The figures of the page are readable on a slow phone | Reported beside P5. Limit 4.0 s |
| P7 | Speed of older pages | At most 10 % slower |
| U1 | Automatic check for accessibility, both languages, light and dark, three sizes | 0 findings |
| U2 | A green sign on a project that nobody outside verified | 0 |
| Q1 | All tests of P00 to P09 | No failure. Every changed count is explained |
| Q2 | Browser tests | Passed at the first try. Every second try is explained |

## How it is checked

- The second program for M1, M5, C1 and C4 lives in `tests/validation/` and imports nothing from the modules it checks.
- C1 and C2 run on PostgreSQL with separate connections. SQLite writes one after another and proves nothing here.
- All of this is **our own checking**. It is no assurance by an outside body.

## What cannot be reached in P10

These points stay blocked whatever the tests say: issuing real credits, a connection to a registry, accreditation, a real verifier, use in business, and P01.
