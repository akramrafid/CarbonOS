# 23. Hand-over to P09

**P09 has not been started.** This document does not define it; the owner does.

## What can be built on

| Need | Use |
|---|---|
| Area, overlap and rules of a site | `geo_shapes.read()`, `area_ha()`, `conflicts()` |
| Images, quality, indices, change | `geo_raster.py`. No database, no network |
| A new satellite source | `geo_sources.py`: an entry with archive, bands, scale and licence, and a test with a stored answer |
| Field evidence from any origin | `POST /api/esg/geo/sites/{id}/field` with a `client_key`. Sent twice, stored once |
| Readings of a water level | The record type `WATER_LEVEL`. A device would need its own origin, calibration and a state for "not checked by a person" |
| What is still missing for a methodology | `geo_practice.py` |
| State of the evidence | `geo_gate.py` |
| A result that can be worked out again | `geo_service.check()` |

## Rules to keep

1. The rules of the [P07 hand-over](../p07/20_PHASE_P08_HANDOFF.md) stay in force.
2. No figure in tonnes from an image without a model that was tested against plots in the region.
3. Missing pixels stay missing. Less than 60 % usable means no figure.
4. A stored image is never replaced. A new processing makes a new version; old results stay and say which version they used.
5. `NOT_CREDITABLE` is decided in the service. The two last steps, outside verification and issue by a registry, can never be set by this software.
6. "Checked by a second person" is not "verified".
7. Positions of private sites never enter messages, logs, addresses of pages, or files that anybody can open.
8. No request to a map service for a private site unless the person asks.
9. The region kept aside in the land-cover test (84 to 96° E, 20 to 28° N) **has been used**. A new model needs a new region or new labels.
10. After every change of a `geo_*.py` file: `tests/test_esg_p08_reference.py` and [geo_planted.py](../../../tests/validation/geo_planted.py).
11. A new table goes into `tenancy.py`, into a migration with its rule, into the sweep across organizations, **and into the list LATER of migration 0017**. Otherwise a new PostgreSQL database cannot be created.

## Ready for P09 when

| # | Criterion | State | Who |
|---|---|---|---|
| 1 | P08 pull request green on its last commit | See the pull request | |
| 2 | The owner has decided on the verdict of P08 | Open | Owner |
| 3 | Exposed keys of P01 replaced. **One belongs to Blynk, a service for devices: it has to be dead before any work on devices** | Open | Account holders |
| 4 | Decision: may work continue while P01 is blocked? | Open | Owner |

Not needed to start, but without them P09 inherits the limits: the conditions in [22](22_P08_ACCEPTANCE_REPORT.md).

## Regular work

| When | What |
|---|---|
| Every three months | Do the archives, their addresses and licences still exist? New versions of the methodologies? |
| After a change in the processing of Sentinel-2 | Test the offset and the quality classes again with a new scene |
| Before a real project | Read the methodology in the version valid on that day, with a specialist |

## Work left on purpose

| Item | Why |
|---|---|
| Biomass map, carbon by area | No plots with position and date in Bangladesh |
| Sentinel-1, elevation model, GEDI | Decision and account needed; radar needs its own tests |
| Own land-cover model | Lost against a published map |
| Neural networks | No local labels to judge them |
| Emissions of rice, coast and biochar | Need measurements and a specialist |
| Sharing with buyers or project developers | Needs an agreement on data and consent |
| Encrypted drafts on the phone | Needs a decision on lost passwords |
| Stored values for long curves | No site has 60 images |
| Tide at the time of an image | No free source with a clear licence was checked |
