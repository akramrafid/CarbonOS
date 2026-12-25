# 01. Baseline and audit of the existing code

## Repository

| Item | State on 25 December 2026 |
|---|---|
| P08 | `cfb9e70e0d93ca1b7989d7e6e42bafc5c2faaa7f`, PR 18, all checks green. As stated in the brief |
| PRs 10 to 18 | Open, not merged, no reviews |
| `main` | `f88ac45`, not protected. It contains nothing of P01 to P08 |
| Working tree | Clean, except for one untracked build folder and these documents |
| P09 branch | Does not exist |

## Where the brief and the roadmap differ

The brief says that the approved roadmap decides. So these points need the owner:

| Topic | Brief for P09 | Approved roadmap and architecture (P00) | Handling |
|---|---|---|---|
| Start | After the security check | Only when a pilot factory provides real devices | **Open**, decision in [00](00_BLOCKER_REPORT.md) |
| Path to the ledger | "Integrate" | Meters may submit activities, never approve them. No path from analysis into the ledger | The stricter rule |
| Workers and storage | Open | One application with workers, on PostgreSQL. A further database only for a measured slow query | Followed in [02](02_ARCHITECTURE_AND_DECISIONS.md) |
| Name | "Real-time environmental monitoring" | A check in CI refuses this wording while no sensor is connected | Pages show "last reading at 10:42" |

## What exists for readings

| Part | State |
|---|---|
| Pages for devices, connection to Blynk | Removed in P01. The status list says "Live sensors: unavailable" |
| Django route for temperature, humidity, air and CO₂ | Still answers. No page uses it |
| Solar meter intervals in the satellite service | Still answers. Used by the solar project record |
| Water level in the field records of P08 | Typed by a person, not a device |
| Meters in the ledger | A meter is a free text on an activity |

## Faults found

> Written before any work. All five were corrected afterwards: [06](06_R00_OLD_FAULTS_CORRECTED.md).

All five are **older than P09** and were confirmed with small scripts on empty databases. **Nothing was corrected**, because work on device code is stopped.

| # | Fault | Shown by | Effect | Planned answer |
|---|---|---|---|---|
| F1 | The Django route accepts impossible values | 9,999 °C, −50 % humidity and "infinite" were stored (201). "Not a number" gave an error 500 | **One "infinite" breaks the history of that person** (500) while it is among the newest 50. By the code, the same happens to staff, who see all readings; other people are not affected | Close the route; readings go through one checked entrance |
| F2 | The solar route drops the time zone instead of converting it | 12:00 +06:00 was stored as 12:00 UTC | Readings from Dhaka are 6 hours wrong, unless the sender converts them. The check "generation at night" then judges the wrong hour | Convert to UTC; refuse times without a zone |
| F3 | The solar route accepts the same hour twice, and overlapping intervals | The same instant once as +06:00 and once as UTC: both stored as "OK". 06:30 to 07:30 beside 06:00 to 07:00: also "OK" | Energy is counted twice | Compare whole intervals, not only the start |
| F4 | A "device signature" is stored and never checked | The text "not-a-signature" was accepted | It looks like proof and is none | Remove the field or check it |
| F5 | A bill and a sub-meter of the same electricity are added | 12,000 kWh on the bill and 5,000 kWh on a hall meter, both approved: 8,500 kg instead of 6,000 kg (test factor 0.5) | Double counting, if a person approves both. The ledger compares the name of the meter, and it cannot know that one lies behind the other | A tree of meters ([02](02_ARCHITECTURE_AND_DECISIONS.md)) |

F5 is not a mistake of the ledger: two separate meters are allowed to add up. It becomes dangerous when sub-meters send data every minute.

**Reach today:** no page uses F1, and the solar figure is energy only since P08. No real customer data are affected. F2 to F4 should be corrected before anybody loads real solar meter data.

## What can be used again

| Need | Exists |
|---|---|
| Separation of organizations, also in PostgreSQL | `tenancy.py` |
| Login with a secret that is stored only as a hash | Invitations of the ledger |
| Work in the background with its own database role | `document_worker.py` |
| Flags with states, assignment, reasons and history | `climate_alerts.py` (P05) |
| Records nobody can change, linked by hashes | `audit_chain.py` |
| Errors that belong together | `uncertainty.py` (P02) |
| Submission, second person, evidence | Ledger and evidence store |

`climate_anomalies.py` is **not** suitable: it judges months, was evaluated for months, and is frozen by its hash. Readings by the minute need rules and tests of their own.
