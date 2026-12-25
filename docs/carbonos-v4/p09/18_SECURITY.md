# 18. Security

Plan: [03](03_THREAT_MODEL.md). **These are tests by the authors. They are no penetration test and no certificate.** The standards for industrial security and for connected devices were not read; no conformity is claimed.

## Each threat of the plan

| # | Threat | What was built | Tested | Result |
|---|---|---|---|---|
| T1 | Somebody pretends to be a gateway | Random key of 256 bits, only its hash is stored; the key opens points of its own gateway only | Wrong, expired, revoked and foreign key; a person's login as key; key as login | Refused, always with the same answer |
| T2 | A key is stolen | Shown once, two keys at a time for a change without a pause, revoking | Message directly after revoking | Refused |
| T3 | An old message again | Batch number and hash of the content | Same content, other content, eight messages at the same moment | Stored once; other content refused and reported |
| T4 | Readings changed on the way or in the gateway | Signature optional; comparison with bills | Content, number and time changed; foreign signature | Refused. **A manipulated gateway that signs is not detected** |
| T5 | One organization sees another | Organization from the key or membership; second layer in PostgreSQL | Every address in the sweep, and below the service | 0 successes |
| T6 | Registering without right | Rights and second person | Each role | Refused |
| T7 | Wrong transformer ratio | Dates, second person, old days keep the old ratio | New ratio from a day on | Past unchanged. A ratio that two people approve wrongly shows only beside a bill |
| T8 | Damaged messages | Limit while reading, strict format | Empty, not JSON, 60,000 nested brackets, too large, "NaN", `1e9`, time without zone | Refused, nothing stored |
| T9 | Too many messages | Limits for each key and organization, own process | Over the limit; load for ten minutes ([16](16_PERFORMANCE.md)) | 429 with waiting time |
| T10 | Alarms switched off | Limits are settings: new version, second person, history | Two people, one decision | Refused for one person |
| T11 | Readings changed later | Append-only by database rule | Direct change in the database | Refused, both databases |
| T12 | Keys leak | Only the last four characters are shown | Planted key searched in answers, history, database, log of the service, page, browser storage, cookies, address and built program | 0 findings |
| T13 | Load curve read by the wrong colleague | **Nothing.** Rights for single facilities do not exist | | **Open, owner decides.** Decided and built in [P09-R01](../p09-r01/06_FACILITY_AUTHORIZATION.md) |
| T14 | Alarm goes to a wrong address | Nothing is sent | Meter code may not import anything that can connect | Holds |
| T15 | Simulated values in a report | Origin fixed; refusal in service and database | Attempt through both | Refused |
| T16 | Way back to a machine | Does not exist | No address and no command in the interface | Holds |
| T17 | Wrong clock | Both times are kept, difference measured | Clock wrong | Reported |

The search for keys (T12) runs in `test_a_key_is_shown_once_and_never_again` and in the browser test. The log and the database of a browser run were searched as well.

## Isolation for gate G00-A

| Condition | Evidence |
|---|---|
| The exposed values were not used, tried, printed or sent | None of them is in the code of this branch, and no test needs one |
| No connection to Blynk or another device service | `test_esg_p09_isolation.py`: no code or setting names it; meter code imports nothing that can connect |
| No real device | `PHYSICAL_DEVICES_BLOCKED`, tested |
| Entrance not reachable from outside | Service of its own in `docker-compose.yml`, not started by default, no published port |
| **Preview at Vercel** | The repository is connected to Vercel, which builds the web pages for every push, also for P01 to P08. Asked once without a login, the preview of P09 sent the visitor to the login of Vercel. It holds pages only: the service, its database and the entrance are not part of it. Which address of a service is set there was not checked, because the settings belong to the owner. The production site was not changed |

## Found during P09

| Finding | Since | Answer |
|---|---|---|
| Five faults in old addresses for readings | Before P09 | [06](06_R00_OLD_FAULTS_CORRECTED.md) |
| Approving and rejecting at the same moment could block each other | Own correction | Same order of locks |
| **New visitors waited up to 30 s and were then refused, once the database was full** (PostgreSQL) | Before P09 | Missing indexes: removing one old workspace read whole tables for each record. 13 s became 1.9 s. Migration 0025 |
| The page stated 95 % as the share needed for a comparison; the service demands 99 % | P09 | Text corrected, a test ties both together |

## Not solved

- Exposed OpenWeather and Blynk values count as compromised until their holders confirm that they are dead (P01).
- The limits for messages count in one process. Several entrance processes need a shared counter.
- On SQLite only the service separates organizations, and keys between tables are not checked. Use PostgreSQL for anything real.
- Encryption on the way, certificates and the proxy were not tested (gate G00-B).
- Protection of keys inside a real gateway: unknown, no gateway.
