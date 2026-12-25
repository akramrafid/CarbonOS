# 00. P09 security gate: **BLOCKED**

Sensors and meters, phase P09. Checked on 25 December 2026.

> **Later on the same day** the owner chose way B: [ADR-0001](../../adr/0001-p09-software-first.md). Isolated software work is open; connections to the outside, real devices and production stay blocked. The report below is unchanged.

**No device work has started.** Two conditions are not met, and only the owner can meet them:

1. **Nobody has confirmed that the old Blynk device token is dead.** P09 requires this before any device work.
2. **No pilot factory with real devices is known.** The approved roadmap says: "It starts only when a pilot factory provides real devices" ([P00, 09](../p00/09_FULL_IMPLEMENTATION_ROADMAP.md)).

P01 remains **BLOCKED**. P02 to P08 remain **CONDITIONAL PASS**.

## What was checked

| # | Question | Answer | How |
|---|---|---|---|
| 1 | Is the old Blynk token revoked? | **Not confirmed** | No statement in the repository, its issues, its pull requests or the hand-over notes. The token was not tried, because that is forbidden |
| 2 | Are the old OpenWeather keys revoked? | **Not confirmed** | The same |
| 3 | Are the exposed values still readable? | **Yes, and more openly than P01 says** | All three stand in **current files of the public `main` branch**, not only in its history. P01 removed them on its own branch, which is not merged |
| 4 | Is `main` protected? | **No** | GitHub: `protected: false`, no rules |
| 5 | Are secret scanning and push protection on? | **Not visible** with the rights of this account. Counted as open | GitHub answers 404 |
| 6 | Does today's code (P08) handle device secrets unsafely? | No secret and no Blynk connection found. **But the old routes for readings have faults** ([01](01_BASELINE_AND_CODE_AUDIT.md)) | Search and tests on empty databases |

Removing a value from a file does not revoke it. Only the account holder can do that.

## What the owner has to do

| # | Action | Who | Done when |
|---|---|---|---|
| 1 | **Blynk:** open the device, create a new token, or delete the device | Account holder | The statement "old token replaced on (date), a request with it is refused" |
| 2 | **OpenWeather and Agro Monitoring:** create new keys, delete the old ones | Account holder | The same statement for both |
| 3 | Look at the usage history of the three accounts | Account holder | Unknown requests reported, or "none" |
| 4 | Protect `main`; turn on secret scanning and push protection | Repository administrator | A direct push is refused |
| 5 | **Decide how P09 may start** (below) | Owner | A or B in writing |

The steps for 1 to 4 are described in [P01, 05](../p01/05_DEPENDENCY_AND_SECRET_REMEDIATION.md). The account holder should test the old values from their own computer and never paste them anywhere. The new Blynk token should stay with its owner: P09 does not need it ([02](02_ARCHITECTURE_AND_DECISIONS.md)).

## The decision about the start

| | A. Keep the roadmap | B. Change the roadmap |
|---|---|---|
| Start | When a factory names its meters and agrees | After actions 1 and 2 |
| What is built | Everything, tested with real devices | Software and a simulator. The connection to a real device stays open |
| Advantage | Protocol, units and faults come from a real place | The software is ready earlier |
| Risk | Waiting | Decisions about gateways and data formats may be wrong and have to be repeated |
| Best possible verdict | Depends on the evidence | The gate for physical devices stays **BLOCKED** |

Recommended: **B, if a factory is expected within some months; otherwise A.** B also needs action 1: the P09 brief forbids going around the gate with another provider.

## Verdicts

| Gate | Verdict | Why |
|---|---|---|
| Security prerequisite (G00) | **BLOCKED** | Points 1 to 5 above |
| Engineering | **NOT EVALUATED** | Nothing was built |
| Science | **NOT EVALUATED** | No readings, no calibration |
| Product | **NOT EVALUATED** | No page was built |
| Commerce | **BLOCKED** | No customer, device or approval |
| Physical devices | **BLOCKED** | No authorised device |
| **P09 as a whole** | **BLOCKED** | |

## What exists now

| Document | Content |
|---|---|
| [01](01_BASELINE_AND_CODE_AUDIT.md) | State of the repository, conflict with the roadmap, five faults in old code |
| [02](02_ARCHITECTURE_AND_DECISIONS.md) | Planned structure, protocols, data, states of a device |
| [03](03_THREAT_MODEL.md) | What can go wrong and the planned answers |
| [04](04_MEASUREMENT_METHODS.md) | Quality of readings, energy, comparison with bills, unusual values |
| [05](05_VERIFICATION_PLAN.md) | Limits fixed in advance, tests, order of work |

These are **plans**. Nothing in 02 to 05 exists as software. The other documents that P09 asks for (tests, measurements, pictures, acceptance, hand-over to P10) need software and were not written.

## When the gate opens

1. Enter the statements for actions 1 and 2 here, with name of the role and date.
2. Check again: `main`, open pull requests, last commit of P08.
3. Create `upgrade/carbonos-v4-p09` from the P08 commit and commit these documents first, so that the limits in [05](05_VERIFICATION_PLAN.md) are fixed before any result.
4. Start with work package 1 in [05](05_VERIFICATION_PLAN.md).
