# ADR-0001: P09 is built as software first, with a simulator

- **Status:** Accepted
- **Date:** 2026-12-25
- **Deciders:** the project owner, in writing, in answer to the [blocker report](../carbonos-v4/p09/00_BLOCKER_REPORT.md)

## Context

The [roadmap of P00](../carbonos-v4/p00/09_FULL_IMPLEMENTATION_ROADMAP.md) says that P09 "starts only when a pilot factory provides real devices". There is no such factory. The security gate of P09 also asks for a confirmation that the exposed Blynk token is dead. There is none. The blocker report offered two ways: wait (A), or build the software and a simulator first (B).

## Decision

The owner chose **B** and divided the gate of P09 into four:

| Gate | Covers | State |
|---|---|---|
| G00-A | Isolated software and simulation | **Open**, under the limits below |
| G00-B | Revoked credentials and any connection to the outside | **BLOCKED** |
| G00-C | Real devices and a check in a factory | **BLOCKED** |
| G00-D | Production and customers | **BLOCKED** |

Limits for G00-A: the exposed values are never used, tested, printed or sent; no connection to Blynk or any other device service; no real device; made-up keys and repeatable simulated readings only; simulated evidence can never enter verified accounting; nothing is deployed or merged. The five faults found by the audit are corrected first (P09-R00).

Work stops if the isolation cannot be guaranteed.

## Consequences

- Positive: the software, its limits and its tests exist when a factory is found.
- Negative: choices about gateways and formats may prove wrong with real meters and have to be repeated.
- **Not decided here:** this does not close P01, does not confirm any revocation and allows no connection to a device.
- Still open for the owner: new keys for Blynk, OpenWeather and Agro Monitoring; a look at the usage of the three accounts; protection of `main`; secret scanning and push protection.

## Alternatives Considered

1. Wait for a factory with real meters (A). Rejected by the owner: the software would start later.
2. Another provider in place of Blynk. Rejected: it would go around the security gate, and none is needed.
