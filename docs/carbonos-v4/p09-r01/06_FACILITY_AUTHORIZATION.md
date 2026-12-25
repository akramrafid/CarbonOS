# 06. Access to single facilities

## Who may do what

| Role | Sees | Contributes | Looks after incidents | Reviews | Administers | Facilities |
|---|---|---|---|---|---|---|
| Owner, ESG administrator | yes | yes | yes | yes | yes | always all |
| Facility manager | yes | yes | yes | no | no | **only those entered; none at the start** |
| Facility operator (new) | yes | no | yes | no | no | **only those entered; none at the start** |
| Data contributor | yes | yes | yes | no | no | all, or limited to single ones |
| Auditor, external reviewer, controller | yes | no | yes | yes | no | all, or limited to single ones |
| Executive viewer (read only) | yes | no | no | no | no | all, or limited to single ones |

An administrator sets this in "Team". It counts from the next request and is written to the audit trail. A change of the role never widens the access unasked. Who leaves and comes back gets no old assignment.

## How it is enforced

1. **Every address is closed to limited people until it is opened by name.** Addresses about the whole organization (ledger, periods, factors, reports) stay closed. A new address is closed by default, and a test counts them.
2. **The service filters every query** of a limited session, whoever wrote the query.
3. **PostgreSQL filters again** with restrictive policies on 21 tables: a query that forgot the filter still returns nothing.

| Area of the brief | State |
|---|---|
| Devices, telemetry, analytics, incidents, calibration, evidence | Limited; tested with foreign identifiers in both directions |
| Exports | Archive files are made by administrators and checked by people who see the whole organization; nobody can download one. All other exports are about the whole organization and closed to limited people |
| Streaming | **Does not exist.** The pages ask again; every question is checked anew |

## Tests

22 tests in `tests/test_esg_facility_access.py`, 2 of them on PostgreSQL only, and one in the browser.

| Attempt | Result |
|---|---|
| Sideways: another facility of the same organization, by identifier, list, parameter, header | Nothing seen, nothing changed |
| Upwards: an operator changes a setting, a manager assigns facilities, somebody raises the own role | Refused |
| Another organization: administrators assign there, the same person in two organizations | Refused; each membership counts by itself |
| Access taken away **while six readers ask without a pause**, five times (PostgreSQL) | No request that begins after the change gets an answer from the facility |
| A query without the filter of the service | PostgreSQL returns no row |
| Every table with a facility has its policy; every role is known | Checked by reading the schema, so a new table fails the test |

**Cost.** One month of one meter: 299 ms for a person who sees everything, 304 ms for a limited one (middle of 40, PostgreSQL, 4.3 million readings, [numbers](evidence/access-speed.json)).

## Limits

- On SQLite, which is for development only, the first lock alone works.
- The second lock is open when the service does not say who is asking for which facilities. It protects against a forgotten filter and not against a service that was taken over.
- A refusal because a code is already in use tells a limited person that the code exists somewhere in the organization, and nothing else.
- The history of a device or meter is found through its own row, which is limited. The history table has no rule of its own.
