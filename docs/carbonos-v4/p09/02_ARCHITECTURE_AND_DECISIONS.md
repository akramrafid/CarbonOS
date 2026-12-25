# 02. Planned architecture and decisions

**Written as a plan before the first line of code.** The aim is the smallest structure that is safe and can carry one pilot factory. The software now exists; what was built differently:

| Decision | Now | Why |
|---|---|---|
| 1. Inside the existing service | Same program, but the entrance runs as a **second process** | The condition "slows other pages in the load test" came true ([16](16_PERFORMANCE.md)) |
| 6. One table for each month | One table | Fast enough with 60 million rows ([16](16_PERFORMANCE.md)) |
| 7. Pages ask every 15 seconds | Every minute | Meters report each minute at most |
| 8. Signatures later | Built, optional for each key | Asked for in R00 |
| Message | Batch number and time are headers, not fields | The signature covers the exact bytes of the content |
| Tables | Slightly different names | [10](10_DATA_MODEL_AND_PROVENANCE.md) |

The rest of this page is the plan as it was.

## Way of a reading

```mermaid
flowchart LR
  subgraph Factory
    D[Meter or sensor] -- "Modbus, pulses:<br/>read only" --> G[Gateway<br/>keeps a buffer]
  end
  G -- "HTTPS, outgoing only" --> I[Entrance<br/>key, limits, format]
  I -- refused --> R[Refused messages<br/>with reason]
  I -- accepted --> S[(Readings<br/>PostgreSQL)]
  S --> Q[Quality rules]
  Q --> A[Energy and trends]
  Q --> F[Flags and incidents]
  A --> C[Comparison with bills]
  C -- "draft, by a person" --> L[Ledger: submit,<br/>second person approves]
```

There is **no way back to the machine**. The software has no command, no switch and no field for one.

## Decisions

| # | Question | Decision | Reason | When to look again |
|---|---|---|---|---|
| 1 | Where does it run? | Inside the existing service, with one worker | Same login, separation and audit. A second system would repeat all of them | Entrance slows other pages in the load test |
| 2 | How do readings arrive? | **HTTPS, in batches, from a gateway** | Passes factory firewalls, needs no new server, can be tested in CI | A pilot factory has only MQTT |
| 3 | MQTT | Not in the first version | Needs a broker with its own users, certificates and care | The same: a small bridge that sends to the entrance |
| 4 | Modbus | Only between meter and gateway, in the factory. Reading functions only | Modbus has no login. It must never be reachable from outside | Never from the cloud |
| 5 | Blynk | **No connection** | Not needed for meters. The exposed token has to die first, and no other service may take its place to get around the gate | The owner asks, after the confirmation |
| 6 | Where are readings stored? | PostgreSQL, one table divided by month. SQLite for tests and the offline demonstration | Enough for a pilot by calculation (below) | A query misses its limit in [05](05_VERIFICATION_PLAN.md) |
| 7 | How do pages stay current? | They ask every 15 seconds | No open connection to protect. A meter reports each minute at most | A measured need |
| 8 | Login of a gateway | One random key for each gateway, stored as a hash, changeable without a pause | As invitations today | Readings shall serve as evidence towards third parties: then signatures, really checked |
| 9 | Delivery | "At least once" from the gateway; each reading is **stored** once | A repeated message has no effect. "Exactly once" from meter to report is **not** promised: a full buffer loses data, and the gap is shown | |

## Data

| Table | Holds |
|---|---|
| `esg_meter_point` | What is measured: facility, equipment, kind, unit, **parent point**, highest possible value, transformer ratio with dates |
| `esg_device` | The device: maker, model, serial number, firmware, origin (`PHYSICAL` or `SIMULATED`, never changeable), state |
| `esg_device_event` | Installed, moved, serviced, removed. Append-only |
| `esg_device_key` | Hash, first and last day, revoked by whom |
| `esg_calibration` | Date, valid until, certificate as evidence, result at each test point. Append-only |
| `esg_reading_batch` | Message: gateway, number, hash, time received, result |
| `esg_reading` | Point, device time, time received, **original value and unit**, converted value, quality, versions. Append-only |
| `esg_incident` | Case with person, state and reason. As the flags of P05 |

Every table carries the organization and gets its rule in PostgreSQL. A reading is never changed. New quality rules or a new calibration make a new result with a new version; the original stays.

**Tree of meters.** Each point names the point it lies behind. The ledger may receive only one source for the same electricity and time. If a bill covers the main meter, a hall meter can explain it but cannot add to it. This answers fault F5 in [01](01_BASELINE_AND_CODE_AUDIT.md).

## Kinds of measurement

A list in the service, not in the page: name, permitted units, what it is, limits.

| Nature | Examples | Adding up |
|---|---|---|
| Counter | kWh, m³ of water or gas, litres | Difference of two readings |
| Momentary value | kW, V, A, °C, % humidity | Average over time; never added |
| State | On, off, fault | Duration |

A new kind is an entry with unit, limits and test, not a new page.

## State of a device

Three questions that must not be mixed:

| Question | Values | Decided by |
|---|---|---|
| What did people do? | Registered → key issued → in service ⇄ paused → removed | A person, with a second one for "in service" |
| What arrives? | Never seen, reporting, late, silent, degraded | The service, from readings only |
| How good is it? | Not checked, calibrated, calibration expired | Certificate |

"In operation" is shown only for *in service* **and** *reporting*. A configured device that never sent anything is "never seen". A removed device cannot come back; its history stays.

## Message

```http
POST /api/esg/meters/readings
Authorization: Bearer <key of the gateway>

{"batch": 4711, "sent_at": "2027-01-15T04:10:02Z",
 "readings": [{"point": "MAIN-1", "at": "2027-01-15T10:10:00+06:00", "value": "48211.3", "unit": "kWh"}]}
```

| Rule | |
|---|---|
| Organization, facility and origin | From the key, never from the message |
| Numbers | As text, so that no digit is lost. Not a number and infinite are refused |
| Time | Needs a zone. More than 5 minutes in the future: refused. Older than 30 days: refused, a person can load it as a file |
| Unit | Must fit the point. Nothing is guessed |
| Size | At most 1,000 readings and 256 KB |
| Batch again, same content | Accepted, no effect |
| Batch again, other content | 409, both kept, flagged |
| One bad reading | The others are stored; the bad one is listed with its reason |
| Too fast | 429 with waiting time. The gateway keeps the data |
| Database not reachable | 503. "Received" is said only after storing |

## Space

Calculated from the row layout (about 170 bytes with index), **not measured**:

| Case | Readings a second | A year |
|---|---|---|
| Pilot: 20 meters with 6 values, each minute | 2 | 63 million, about 11 GB |
| 100 devices with 5 values, each minute | 8 | 263 million, about 45 GB |
| 100 devices with 5 values, each 15 minutes | 0.6 | 18 million, about 3 GB |

Original readings stay as long as a report that uses them. Hourly values are kept beside them, never instead of them. Deleting needs a rule from the owner.

## Simulator

A program that sends messages through the same entrance, with a fixed seed. It can only get keys of a device with the origin `SIMULATED`, and only in a demonstration organization. The origin is part of every reading, figure, flag, page and export. A database rule refuses a ledger draft from it, also if the service had a fault.

## Open questions for the pilot factory

1. Which meters exist: maker, model, interface, transformer ratios?
2. Is there a gateway, and who looks after it?
3. May it open connections to the outside?
4. Who owns the readings, and who may see them?
5. When was each meter calibrated, and by whom?
