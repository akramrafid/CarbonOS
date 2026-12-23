# CarbonOS ESG SaaS — Deployment, Operations & Recovery Runbook

**Environment:** Production / Staging / Local Demo  
**Database Target:** PostgreSQL 16 (Production) / SQLite StaticPool (Test harness only)  
**Containerization:** Docker & Docker Compose  

---

## 1. Environment Variable Reference

| Variable Name | Required | Default | Allowed Values | Purpose & Safety Rule |
|---|---|---|---|---|
| `ESG_ACCESS_MODE` | Yes | `protected` | `isolated_demo`, `local_dev`, `private_single_tenant`, `protected`, `oidc` | Controls demo session provisioning. In production, must be `protected` or `oidc`. |
| `ESG_AUTH_JWT_SECRET` | Required if no JWKS | None | 256-bit hex/string (min 32 chars) | HS256 secret for signing and verifying tokens. Fails closed (503) if empty in protected mode. |
| `ESG_AUTH_JWKS_URL` | Optional | None | Valid HTTPS URL | OIDC JWKS endpoint for RS256/ES256 public key verification. |
| `ESG_ENV` | Optional | `development` | `development`, `staging`, `production` | When set to `production`, demo mode is strictly disallowed. |
| `DATABASE_URL` | Yes | SQLite in test | `postgresql+psycopg2://carbonos_app:pass@host:5432/dbname` | The service's own role, never the owner or an administrator: production refuses to start with more rights. Name the driver: `postgresql://` alone selects one that is not installed. |
| `ESG_APP_DB_ROLE` | Optional | `carbonos_app` | A role name | The role that receives its rights when the migration runs. |
| `CHROMA_PERSIST_DIR` | Optional | `/app/data/chroma` | Absolute directory path | Vector storage persistence directory. Falls back to in-memory store if Chroma is uninstalled. |
| `ESG_PLATFORM_OPERATOR_SUBS`| Optional | None | Comma-separated subject IDs | Principals authorized to ingest into global regulatory corpora. |

---

## 2. Docker Compose

[`docker-compose.yml`](../../docker-compose.yml) sets up the database, runs the migrations once, and then starts the services. Put these in `.env` first; use long random letters and digits, because three of them are part of an address:

`POSTGRES_PASSWORD`, `MIGRATOR_DB_PASSWORD`, `APP_DB_PASSWORD`, `WEB_DB_PASSWORD`, `REDIS_PASSWORD`, `DJANGO_SECRET_KEY`, `ESG_AUTH_JWT_SECRET`.

| Role | Used by | May |
|---|---|---|
| `carbonos_admin` | No service. Set-up and backups only | Everything |
| `carbonos_migrator` | The `migrate` container, which ends when it is done | Create and change tables |
| `carbonos_app` | The inference service | Read and write rows of the organisation it acts for. No schema change, no edit of the audit trail or of locked reports |
| `carbonos_web` | The Django service | Its own database `carbonos_web`. It cannot open the ledger database |

The steps are tested against PostgreSQL 16 by [`scripts/db/check_roles.sh`](../../scripts/db/check_roles.sh). The containers themselves have not been started, because no Docker server was available.

---

## 3. Health & Readiness Endpoints

- **Health Check:** `GET /api/esg/health`
  - Returns `200 OK` with database connection latency, system uptime, and version tag.
  - Public unauthenticated endpoint for container orchestrators (Kubernetes liveness probe).
- **Demo Status:** `GET /api/esg/demo/status`
  - Returns current operating access mode and demo label watermark.

---

## 4. Disaster Recovery & Backup Drill

### Database Backup
```bash
pg_dump -U carbonos_admin -d carbonos_db -Fc > /backups/esg_backup_$(date +%Y%m%d_%H%M%S).dump
```

### Restore Drill Procedure
1. Create a clean disposable database:
   ```bash
   createdb -U carbonos_admin carbonos_db_recovery_test
   ```
2. Restore from backup dump:
   ```bash
   pg_restore -U carbonos_admin -d carbonos_db_recovery_test /backups/esg_backup_latest.dump
   ```
3. Verify table counts and row integrity:
   ```sql
   SELECT count(*) FROM esg_organization;
   SELECT count(*) FROM esg_activity_record;
   SELECT count(*) FROM esg_calculation_run;
   ```
4. Start the service on the recovered copy and open `GET /api/esg/audit-events/verify` for each organisation. It checks the audit chain and recalculates every locked report.

**Never point the test suite at a database with data in it.** The tests empty the database they are given.

The dump holds the policies and rights, not the roles. On a new server run `scripts/db/create_roles.sql` first.

---

## 5. An existing database moves to separate roles

Tested from a P01 database (revision 0015) to the current one. Do this once, in a maintenance window, after a backup. Try it on a restored copy first.

1. Stop the services. As administrator run `psql -v db=carbonos_db -f scripts/db/create_roles.sql postgres` and set both passwords with `\password`.
2. Hand the tables to the migration role: `psql -v ON_ERROR_STOP=1 -f scripts/db/hand_over.sql <address of the administrator>`.
3. Run the migration as `carbonos_migrator`: `python -m esg_rag.database` in `inference/`, with `--with-dmrv` for the full service.
4. Give the service the address of `carbonos_app` and start it. It checks its own role and stops if something is wrong.

### Going back

`alembic downgrade 0015` restores the schema of methodology 1.4 with every stored value, and removes the policies. It refuses when rows exist that the older schema cannot hold, for example a second base-year version. Restore the backup in that case. Migrations are tested in both directions on a copy of a 1.4 database.
