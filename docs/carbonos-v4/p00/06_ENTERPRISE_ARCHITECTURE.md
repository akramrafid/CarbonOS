# 06. CarbonOS 4.0 enterprise architecture

## 1. Summary

Build CarbonOS 4.0 as **one well-structured Python application with separate workers, on PostgreSQL and object storage**, with the existing Next.js front end. Keep the deterministic accounting code. Do not split into microservices, and do not rewrite in Rust, Go or Node.

The audit found logic and trust problems: missing checks, weak labels, three ways to authenticate, twelve calculators. More services would multiply those problems. None of them comes from the speed of Python.

## 2. Today

```mermaid
flowchart LR
  B[Browser] --> N[Next.js on Vercel]
  B -. own calculators .-> B
  N --> R[Render service<br/>inference.main]
  R --> ESG[ESG router<br/>OIDC or JWT, membership]
  R --> MRV[dMRV routers<br/>two auth systems]
  R --> ML[PyTorch, Earth Engine]
  N -. optional .-> D[Django<br/>farmers, registry bridge]
  ESG --> P[(PostgreSQL or SQLite)]
  MRV --> P
  D --> P2[(Django database)]
```

Problems this creates:
- A heavy process that must load machine-learning libraries before it can serve a ledger page
- Two authentication models and a second web framework
- Calculations in the browser that compete with the ledger

## 3. Target

```mermaid
flowchart TB
  subgraph Client
    W[Next.js web app<br/>English and Bangla]
  end
  subgraph API["CarbonOS API (one deployable)"]
    G[Identity, tenancy, policy, rate limits]
    E1[1 Accounting]
    E2[2 Climate intelligence]
    E3[3 Decarbonisation]
    E4[4 Satellite and dMRV]
    E5[5 Compliance and evidence]
    E6[6 Supplier and industrial]
    E7[7 Registry and project integrity]
    E8[8 Security and data platform]
  end
  subgraph Workers
    J1[Documents and OCR]
    J2[Forecast and optimise]
    J3[Satellite and ML]
  end
  DB[(PostgreSQL + PostGIS<br/>row-level security)]
  OS[(Object storage<br/>object lock)]
  W --> G
  G --> E1 & E2 & E3 & E4 & E5 & E6 & E7
  E8 --- G
  E1 & E3 & E4 & E5 & E6 & E7 --> DB
  E5 --> OS
  DB -- job table --> J1 & J2 & J3
  J1 & J3 --> OS
  J1 & J2 & J3 --> DB
```

The API and workers share one codebase and use different images. Only the satellite and ML worker carries PyTorch and geospatial libraries.

## 4. Engine dependencies

```mermaid
flowchart LR
  E8[8 Security and data] --> E1[1 Accounting]
  E8 --> E5[5 Evidence and compliance]
  E1 --> E5
  E5 --> E2[2 Climate intelligence]
  E1 --> E2
  E1 --> E3[3 Decarbonisation]
  E2 -- forecast only --> E3
  E6[6 Supplier and industrial] --> E1
  E4[4 Satellite and dMRV] --> E7[7 Registry and integrity]
  E5 --> E7
```

One rule matters most: **no arrow runs from engine 2, 3 or 4 into engine 1.** AI, planning and satellite results never write to the emissions ledger. A person must submit them as an activity, with evidence, through the normal approval path.

## 5. Engine contracts

| Engine | Owns | Provides | Must never |
|---|---|---|---|
| 1 Accounting | Activities, factors, periods, runs, snapshots | `calculate`, `lock`, `restate`, read-only totals with version | Use an unapproved factor or fill a gap silently |
| 2 Climate intelligence | Extractions, retrieval index, forecasts, anomaly flags | Suggestions with source, model version and confidence basis | Write to the ledger or answer without a citation |
| 3 Decarbonisation | Measures, scenarios, targets | Optimised plan with assumptions and ranges | Present a plan as a reported result |
| 4 Satellite and dMRV | Sites, scenes, plots, estimates | Estimate with method, interval, scene date, origin | Return a creditable figure without a verified baseline |
| 5 Compliance and evidence | Documents, hashes, disclosures, audit events | Evidence packages, framework mappings | State compliance or assurance |
| 6 Supplier and industrial | Suppliers, requests, meters, connectors | Normalised activity submissions | Approve its own submissions |
| 7 Registry and integrity | Projects, monitoring periods, verifier decisions, serials | Verifier-ready dossier; an adapter for each real registry | Create a serial or status that no registry issued |
| 8 Security and data | Tenants, identities, roles, keys, jobs, retention | Principal, policy decision, job queue | Trust a role claimed in a token without membership |

### Common result envelope
Every numeric response uses the same shape, so the interface can always show provenance:

```json
{
  "value": "6.173", "unit": "tCO2e",
  "data_class": "calculated",
  "period": {"from": "2025-01-01", "to": "2025-01-31"},
  "uncertainty": {"low": null, "high": null, "status": "unknown", "reason": "Factor has no stated uncertainty"},
  "method": {"id": "carbonos-ghg-scope12", "version": "1.4"},
  "sources": [{"type": "document", "id": "…", "sha256": "…"}],
  "run_id": "…", "input_hash": "…"
}
```

`data_class` is one of `measured`, `calculated`, `modelled`, `simulated`, `illustrative`, `external` or `not_available`. A result without it fails contract tests.

## 6. Decisions

All are **proposed**, and need approval at the P00 gate. On approval, copy each into `docs/adr/`.

### ADR-1. Modular monolith with workers
- **Options:** keep as is; microservices per engine; modular monolith.
- **Choice:** modular monolith. The team is small, and locking a period needs one database transaction across several tables.
- **Cost:** module boundaries need enforcement by an import check in CI.
- **Revisit when:** one engine needs a different release cycle or scale profile, shown by measurements.

### ADR-2. Keep Python for calculation
- **Options:** Rust, Go, Node, Python.
- **Choice:** Python with `Decimal`. It is tested, with a mutation score above 80%.
- **Revisit when:** profiling a real workload shows calculation, not the database, is the bottleneck.

### ADR-3. PostgreSQL as the single system of record
- **Options:** PostgreSQL alone; plus DuckDB; plus a warehouse.
- **Choice:** PostgreSQL with PostGIS. SQLite stays for tests and the offline demo. Add DuckDB only for a measured slow query, and never label a response with an engine that did not run.

### ADR-4. Tenant isolation in the database
- **Options:** application filters; schema per tenant; row-level security.
- **Choice:** keep application filters and add row-level security beneath them. C-07 shows what one missed filter does.
- **Cost:** each request sets the tenant in its transaction, and connection pooling needs testing.

### ADR-5. Append-only audit trail
- **Options:** convention; triggers plus hash chain; external ledger or blockchain.
- **Choice:** triggers, a hash chain per tenant, and a daily chain head written to locked object storage. A blockchain adds cost without helping an auditor.

### ADR-6. PostgreSQL job queue
- **Options:** Celery with Redis; Temporal; PostgreSQL `SKIP LOCKED`.
- **Choice:** the PostgreSQL adapter that already exists in `job_queue.py`. Remove the unused adapters.
- **Revisit when:** jobs exceed about 50 per second, or need long multi-step workflows.

### ADR-7. HiGHS through SciPy for optimisation
- **Options:** OR-Tools; Pyomo with an external solver; SciPy HiGHS; a heuristic.
- **Choice:** SciPy `milp`. Our small trial matched full enumeration (see [02](02_ENGINE_COMPLETENESS_MATRIX.md)).
- **Revisit when:** a real portfolio takes longer than 10 seconds.

### ADR-8. One identity system
- **Options:** keep three; standardise on OIDC with membership.
- **Choice:** the ESG service's OIDC and membership model for every route. Tokens move from browser storage to a secure, HTTP-only session cookie.

### ADR-9. Retire Django gradually
- **Options:** keep; rewrite now; move as features are rebuilt.
- **Choice:** fix C-07 now, freeze new features, then move farmer and registry functions when P08 and P10 rebuild them. Data and history are preserved.

### ADR-10. Open satellite stack
- **Options:** Google Earth Engine; commercial provider; open STAC catalogues with cloud-optimised images.
- **Choice:** open STAC access as the default, with Earth Engine as an optional adapter. Commercial Earth Engine terms must be checked before paid use.

### ADR-11. Stay on Next.js; one map library
- **Choice:** keep Next.js and Tailwind. Use MapLibre and retire Leaflet. Build charts on the existing SVG components.

## 7. Deployment

| Stage | Shape | Use |
|---|---|---|
| Demo | ESG-only API image, one small always-on instance, SQLite or managed PostgreSQL, demo tenant only | Presentations |
| Pilot | API, document worker, managed PostgreSQL with point-in-time recovery, object storage with lock | 3–5 factories |
| Production | Two or more API instances, separate workers, read replica, web firewall, central logs | Paying customers |
| National | The same images in a government-approved data centre, customer-held keys, national identity adapter | Only after a signed agreement |

The national stage is a design option. No agreement, endorsement or hosting arrangement exists today.

**Service targets for the pilot:** 99.5% monthly availability, 95% of ledger reads under 500 ms, recovery point of 15 minutes, recovery time of 4 hours, and a restore drill every quarter. None has been measured yet.

## 8. Security controls

- Deny by default; a role comes from membership, never from a token claim.
- Separate database roles for the application, migrations and read-only audit.
- Secrets in the host's secret store; secret scanning in CI and before each push.
- Files scanned for malware, limited by type and size, and parsed in a worker without network access.
- Shared rate limits by tenant and by address.
- Prompts treat documents as untrusted data; the copilot has read-only tools.
- Dependency audits for Python and npm on every pull request.
- Retention periods and deletion requests handled per tenant.
- Demo and production tenants use different deployments and databases, so production can never fall back to demo data.
