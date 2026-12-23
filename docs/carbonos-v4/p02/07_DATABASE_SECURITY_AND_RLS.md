# 07. Database security and separation of customers

Code: [`tenancy.py`](../../../inference/esg_rag/tenancy.py), migration `0017`, [`create_roles.sql`](../../../scripts/db/create_roles.sql).

## Two locks instead of one

Until now only the application separated customers: every query had to name the organisation. That lock stays. PostgreSQL is now the second one. **If a query ever forgets its filter, the database still returns only the rows of the organisation the request was approved for.**

| | |
|---|---|
| Tables protected | 31 |
| Who the request is for | Taken from the verified token and the membership in the database. Never from what a user sends |
| How long the setting lasts | One transaction. Nothing stays on a pooled connection |
| No setting | No rows |

## Roles

| Role | Used by | Cannot |
|---|---|---|
| `carbonos_migrator` | The migration step, which then ends | Bypass policies in other databases, create roles |
| `carbonos_app` | The running service | Create or change tables, switch policies or triggers off, edit the audit trail, locked reports or stored calculations, become another role |
| `carbonos_web` | The Django service, in its own database | Open the ledger database |

In production the service checks its own role when it starts. **It refuses to run as a superuser, as the owner of the tables, or when a policy is off.** It also never changes the schema itself.

## Tests, run as the restricted role

| Attempt | Result |
|---|---|
| Read without an organisation | Nothing |
| A query without a filter | Only the own organisation |
| Insert, change or move a row for another organisation | Refused |
| Two organisations after each other on **one** connection | Nothing carried over |
| Name another organisation in the request header | Refused unless the person is a member |
| Every route that takes an identifier, with an identifier of another customer | Refused (`test_esg_cross_tenant_sweep`) |
| Policy switched off on one table | Start refused |
| Older schema than the code needs | Start refused |

`check_roles.sh` repeats the set-up of the compose file on an empty database, as an operator would, and tries 12 forbidden actions. It runs in CI.

## Found on the way

- **A customer's bill estimate had stored a synthetic grid factor that all customers could see.** Found because the restricted role could not write it. Now each organisation has its own.
- **The compose file could not have started.** It connected as the database superuser, which the service now refuses. It also gave Django the superuser on the ledger database, and it named a database driver that is not installed. It now has a migration step, separate roles and a separate database for Django (`ac9492f`).

## Migrations and going back

| Migration | What it does |
|---|---|
| `0016` | New columns and tables for factors, Scope 3 and base year; stored calculations and decided factors can no longer be changed |
| `0017` | Turns on the policies |

Both only add. Both can be undone, tested on SQLite and PostgreSQL with a database that the 1.4 code filled. `0016` stops, without changing anything, when it finds rows that need a person. The way back stops when newer rows would be lost. Moving an existing P01 database to the separate roles was tried from start to finish with [`hand_over.sql`](../../../scripts/db/hand_over.sql). Steps: [runbook](../../esg/DEPLOYMENT_AND_RECOVERY.md), section 5.

## Limits

- **SQLite has no such policies.** It is for development and the offline demonstration. Production refuses it.
- The satellite tables are not covered. They have their own access rules and are not part of the ledger.
- The service role may delete audit rows of **demonstration** organisations, because those are removed after a time. A trigger refuses it for all others, and an organisation cannot be turned into a demonstration later.
- A database administrator can still remove triggers and rewrite history. Only a checksum kept outside the database would show it.
- The roles have not been set up on a real server, because nothing is deployed. The containers were not started: no Docker server was available.
