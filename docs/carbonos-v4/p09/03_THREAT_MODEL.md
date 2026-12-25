# 03. Threat model

**Written as a plan.** What was built and tested stands in [18](18_SECURITY.md). Written by the team itself; no specialist from outside has read it.

## What has to be protected

| Good | Why |
|---|---|
| Machines and people in the factory | An error here can injure somebody. **Therefore CarbonOS only reads** |
| Correct figures | Reports and money depend on them |
| Load curves of a factory | They show shifts, orders and standstill to a competitor |
| Keys of gateways | Whoever has one can send false readings |

## Borders

| From | To | Trust |
|---|---|---|
| Meter | Gateway | None by technique: Modbus has no login. The factory network must be closed |
| Gateway | CarbonOS | Key and encryption. The content is still only a claim |
| Reading | Ledger | A person submits, another approves |
| Simulator | Everything | Marked for ever, no way into real reports |

## Threats

| # | Threat | Planned answer | Test |
|---|---|---|---|
| T1 | Somebody pretends to be a gateway | Random key of 256 bits, only as a hash in the database, valid for named points only | Wrong, revoked, expired and foreign key; key of A for a point of B |
| T2 | A key is stolen | Shown once. Exchange with a short overlap. Revoking works for the next message | Message directly after revoking |
| T3 | An old message is sent again | Same number and content: no effect. Other content: refused and flagged | 1,000 repetitions: same number of rows |
| T4 | Readings are changed on the way or in the gateway | Encryption protects the way only. **A manipulated gateway or meter is not detected by this**; comparison with bills can show it | Planted differences |
| T5 | One organization sees another | Organization from the key or membership, never from the message; rules in PostgreSQL | Every new address in the sweep, also below the service |
| T6 | Somebody registers or changes a device without right | Rights in the service; second person for "in service", transformer ratio and calibration | Each role on each address |
| T7 | A wrong transformer ratio multiplies every figure | Ratio with dates and second person; comparison with nameplate and bill | Planted wrong ratio |
| T8 | Damaged messages: huge, deeply nested, not a number, wrong unit, wrong time | Limit before reading; strict format; reasons without content | List of attacks and random messages |
| T9 | Too many messages stop the service | Limit for each key and organization; own database connections; small answer 429 | Flood by one gateway while others and the pages keep working |
| T10 | Alarms are switched off | Changes are recorded with person and reason; critical rules need a second person | Each role; history complete |
| T11 | Readings or incidents are changed later | Append-only by database rule; hash for each batch in the audit chain | Direct change in the database is refused |
| T12 | Keys leak through logs, error texts, browser storage or the published program | Only the last four characters are ever shown | Search for a planted key in all of these |
| T13 | Load curves are read by the wrong person of the same organization | Rights by facility are **missing in CarbonOS today**. Owner decides | Open |
| T14 | An alarm message goes to a wrong address | No sending in the first version. Later only to confirmed addresses, turned on by an administrator | No outgoing connection in the test |
| T15 | Simulated values enter a report | Origin cannot be changed; database rule against drafts | Attempt through service and database |
| T16 | The way back is misused to control machines | **It does not exist**: no address, no table, no text for commands. Gateways open connections only outwards | Search in CI for writing Modbus functions |
| T17 | A clock is wrong or changed | Time of the device and of receipt are both kept; difference is measured | Clocks 10 minutes and 1 day off |

## Known remaining risks

- A person with access to the meter or gateway can falsify readings. Only a seal, inspection and comparison with bills help.
- The limit for each key counts in one process. With several processes it needs a shared counter (known since P02).
- On SQLite only the service separates organizations.
- Rights by facility (T13) do not exist.

## Not claimed

Automatic tests are not a penetration test. The usual standards for industrial security and connected devices were **not read** for this document; it claims no conformity with any of them.
