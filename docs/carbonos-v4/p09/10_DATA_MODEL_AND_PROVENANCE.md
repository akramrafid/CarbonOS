# 10. Data and their origin

Nine tables in the existing database (migration 0024), one empty column in the ledger, and indexes (migration 0025). No new database product: 60 million readings were measured on PostgreSQL ([16](16_PERFORMANCE.md)).

| Table | Holds | Append-only |
|---|---|---|
| `esg_device` | Device and its state | No, but the database refuses a change of anything except the state, and any change after "removed" |
| `esg_meter_point` | What is measured, where, in which unit | Yes |
| `esg_meter_setting` | Versions of the settings: wiring, ratio, limits | Yes |
| `esg_meter_event` | History: who, what, when, why; approvals and refusals | Yes |
| `esg_device_key` | Hash of the key, end, public key | No (can be revoked) |
| `esg_calibration` | Certificates | Yes |
| `esg_reading_batch` | Each message: hash of the content, times, counts, refusals, grade | Yes |
| `esg_reading` | Point, instant, **value as text exactly as sent**, message, time received | Yes |
| `esg_incident` | Cases for people | No, each step is in the history |

## What the database itself refuses

These rules hold even if the program is wrong. Each was tried by writing directly into the database, on SQLite and PostgreSQL (`test_0024_adds_meters_and_holds_what_no_program_may_do`).

| Attempt | SQLite | PostgreSQL |
|---|---|---|
| Change or delete a reading, message, setting, certificate or event of a real organization | Refused | Refused |
| A second value for the same point and instant | Refused | Refused |
| Change the origin of a device | Refused | Refused |
| A ledger record that points to a simulated meter, or to one of another facility or organization | Refused | Refused |
| A simulated message for a real device, a real reading in a simulated message | Service only | Refused by keys that include the origin |
| Two decisions about one setting | Refused | Refused |
| Read or write rows of another organization | Service only | Refused by row-level security |

A demonstration workspace can be deleted as a whole, as before.

## Way of a figure back to its origin

```mermaid
flowchart RL
  F[Figure on the page] --> S[Setting in force<br/>on that day]
  F --> V[Versions of the calculation<br/>and of the rules]
  F --> R[Readings, digits as sent]
  R --> B[Message: hash, times, grade]
  B --> K[Key and gateway]
  K --> P[Person who made the key,<br/>person who let it send]
  S --> A[Person who proposed,<br/>person who approved]
```

Figures are **not stored**. They are worked out again from the readings each time, so nothing can become out of date. Each answer names the versions that made it. The page shows the readings behind a figure under "See the readings".

## Simulated or not

The origin is decided once, when the device is registered. It is part of the device, the point, the setting, the message and each reading. Every answer of the service that contains a simulated figure says `simulated: true`. A signature does not change it: a simulated device that signs stays `SIMULATED`.

## Personal and sensitive data

- Readings carry no names. People appear only by their existing account number in the history.
- A load curve shows shifts and standstill. **Everyone in the organization can see all its facilities.** (Until P09-R01, which added access to single facilities: [06](../p09-r01/06_FACILITY_AUTHORIZATION.md).) Rights for single facilities do not exist in CarbonOS (T13 in [03](03_THREAT_MODEL.md)); the owner decides.
- There is no automatic deletion of old readings. How long they are kept is a decision of the owner.

## Different from the plan in [02](02_ARCHITECTURE_AND_DECISIONS.md)

| Plan | Built | Why |
|---|---|---|
| One table for each month | One table | 60 million rows meet the limits without it. Dividing can follow when old months have to be moved away |
| Hourly values kept beside the readings | Nothing kept, always calculated | A month is fast enough; a second truth is avoided |
| Table `esg_device_event` | `esg_meter_event`, for devices, points, settings, keys and incidents | One history |
| Limits stored in the point | Own table `esg_meter_setting` with versions | A new ratio must not change last month |
| Kept refused messages | Hash, time and first 200 characters of a changed or wrongly signed message; counts and reasons for single readings | Enough to investigate, no store for an attacker to fill |
