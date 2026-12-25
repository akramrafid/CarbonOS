# 03. What was built

| Part | Where | In short |
|---|---|---|
| Access to single facilities | `auth.py`, `tenancy.py`, `members.py`, migration 0026 | Two locks: a filter in every query of the service, and a restrictive policy in PostgreSQL |
| Checks by a timer | `meter_watch.py`, `notice_sink.py` | A process of its own; the table is the queue; one look is one transaction |
| Stopping | `stopping.py` | A plain flag in place of an event with a lock |
| Retention and archive | `meter_retention.py` | Two people; copies in files that can be checked; no deletion |
| Encrypted way | `integrations/gateway/carbonos_gateway.py`, `tests/tls_lab.py` | An example gateway that speaks HTTPS only |
| Rule for unusual use | `meter_flags.py`, version 3 | Tests itself on each meter, says when it cannot judge; request of its own |
| Refusals | `database.py`, `router.py` | Text that cannot be stored or repeated is refused, at one place for all addresses |
| Pages | `src/views/platform/esg/monitoring/` | [10](10_UI_EVIDENCE.md) |
| Speed | `views.jsx`, `workspaceStart.js` | Script and figures start with the page ([05](05_MOBILE_PERFORMANCE.md)) |

The files are in `inference/esg_rag/` if no other folder is named.

**Database.** Migration 0026 adds the tables for assignments, timers, checks, notices, policies and archives, the role "facility operator" and the restrictive policies. It changes no reading and no record of the ledger. The way up and down is tested on SQLite and PostgreSQL.

**No new dependency.** The gateway uses Python's standard library. The invented certificates are made by a library that the service already uses for signatures.

**Not changed:** the calculation of emissions (P02, P06), the forecast and its frozen test (P05), the disclosures (P07), the evidence gate for land (P08) and the seven-minute core of the demonstration.

**For whoever runs the platform:** apply migration 0026, start `python -m esg_rag.meter_watch` beside the service, and connect as the restricted database role. Set `ESG_ENV=production` behind a proxy that passes on the scheme, otherwise the entrance refuses readings or cannot tell an open line from an encrypted one.
