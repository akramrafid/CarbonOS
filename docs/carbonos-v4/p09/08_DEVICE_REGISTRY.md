# 08. Register of devices, measuring points and settings

What people write down about meters. **Writing something down makes nothing true:** a setting counts only after a second person approved it, and whether a device works is read from its messages, never from the register.

Code: `inference/esg_rag/meter_registry.py`. Tests: `tests/test_esg_p09_meters.py`, class `Registry`.

## What is kept

| Thing | Content | Can it change? |
|---|---|---|
| Device | Role (gateway or meter), maker, model, serial number, firmware, origin (`PHYSICAL` or `SIMULATED`), state | Only the state, in fixed steps. The origin never, also not by a direct change in the database |
| Measuring point | Code, name, kind of measurement, unit, facility, origin | No |
| Setting of a point | From when, which device, **which meter stands in front of it**, transformer ratio, digits of the counter, limits, working hours, number on the bill | No. A change is a new version with its own first day; the past keeps its own |
| Key of a gateway | Hash, last four characters, end, public key for signatures | It can be revoked, never brought back |
| Calibration | Certificate as evidence, laboratory, days, test points, uncertainty | No |
| History | Who did what, when, why | Append-only |

## Who may do what

| Step | Right | Second person? |
|---|---|---|
| Register a device or a point, propose a setting or certificate | Data contributor, administrator | |
| Approve a setting or certificate | Reviewer, administrator | **Yes**, never the one who wrote it |
| Let a device send | Reviewer, administrator | **Yes** |
| Pause or remove a device | Data contributor, administrator | No: stopping must be easy |
| Make or revoke a key | Administrator | |
| Look | Every member, auditor too | |

A certificate is approved only if its document in the evidence vault was approved before.

## Three questions that are never mixed

| Question | Answers | From where |
|---|---|---|
| May it send? | Registered, in service, paused, removed | A person |
| Was it heard? | Never heard, heard recently, silent, not in service | Its messages only. Silent: four times the usual distance, at least 15 minutes |
| How good is it? | Calibrated for these days, or not | Certificate |

A configured device that never sent anything is "never heard". The word "operational" does not appear.

## Kinds of measurement

| Nature | Kinds | Adding up |
|---|---|---|
| Counter | Electricity (kWh, MWh, Wh), reactive energy, gas, water, fuel | Difference of two readings |
| Momentary value | Power, voltage, current, temperature, humidity, pressure | Mean over the measured time |
| State | Off, on, fault | Duration |

A state has no curve on the page yet; its durations are in the answer of the service. Production quantities, vibration and power factor as a reading are **not** kinds: nobody has named a device for them.

## Real devices: closed

`PHYSICAL_DEVICES_BLOCKED` in the code answers "Real devices are not released yet (gate G00-C)". A real device can be written down for planning. It gets no key and cannot be put into service by anybody. Opening this is a change of the code after a decision of the owner, not a setting on a page.

Simulated devices exist only in demonstration workspaces. An ordinary organization is refused.
