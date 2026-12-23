#!/usr/bin/env bash
# Follow create_roles.sql exactly as an operator would, on a new and empty database, and check what each role can do.
#   ADMIN_DATABASE_URL=postgresql://admin:password@host:5432/postgres bash scripts/db/check_roles.sh
# For a TEST cluster only: it creates the two roles with throwaway passwords, and removes the roles and the database again.
set -euo pipefail
cd "$(dirname "$0")/../.."
PY="${ESG_PYTHON:-python}"; ADMIN="$ADMIN_DATABASE_URL"; DB="carbonos_role_check"
HOST="${ADMIN#*@}"; HOST="${HOST%/*}"
if [ -n "$(psql "$ADMIN" -Atc "SELECT 1 FROM pg_roles WHERE rolname IN ('carbonos_migrator','carbonos_app') UNION SELECT 1 FROM pg_database WHERE datname='$DB'")" ]; then
  echo "The roles or the database $DB already exist here. Refusing: this script would remove them."; exit 2
fi
trap 'psql "$ADMIN" -q -c "DROP DATABASE IF EXISTS $DB" -c "DROP ROLE IF EXISTS carbonos_app" -c "DROP ROLE IF EXISTS carbonos_migrator"' EXIT
PASS="$("$PY" -c 'import secrets; print(secrets.token_hex(16))')"
psql "$ADMIN" -q -v ON_ERROR_STOP=1 -c "CREATE DATABASE $DB"
psql "$ADMIN" -q -v ON_ERROR_STOP=1 -v db="$DB" -f scripts/db/create_roles.sql
psql "$ADMIN" -q -v ON_ERROR_STOP=1 -c "ALTER ROLE carbonos_migrator PASSWORD '$PASS'" -c "ALTER ROLE carbonos_app PASSWORD '$PASS'"
MIGRATOR="$HOST/$DB"; APP="postgresql://carbonos_app:$PASS@$HOST/$DB"
start() { # start <role>: what the service does in production before it answers a request
  ( cd inference && ESG_ENV=production DATABASE_URL="postgresql+psycopg2://$1:$PASS@$HOST/$DB" "$PY" -c "from esg_rag.database import init_db; init_db()" )
}
refused() { # refused <what> <command...>
  local what="$1"; shift
  if "$@" > /dev/null 2>&1; then echo "FAILED: $what was allowed"; exit 1; fi
  echo "refused, as it should be: $what"
}
refused "service start before the tables exist" start carbonos_app
( cd inference && DATABASE_URL="postgresql+psycopg2://carbonos_migrator:$PASS@$MIGRATOR" "$PY" -m esg_rag.database )
start carbonos_app && echo "ok: the service starts as carbonos_app"
refused "service start as the migration role" start carbonos_migrator
app() { psql "$APP" -v ON_ERROR_STOP=1 -Atc "$1"; }
[ "$(app 'SELECT count(*) FROM esg_facility')" = 0 ]
# One organization with one audit event, written by the owner, so that "delete" has something to refuse.
psql "postgresql://carbonos_migrator:$PASS@$MIGRATOR" -q -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO esg_organization (id, name, is_demo, created_by_sub, created_at) VALUES ('org-check', 'Role check', false, 'check', now());
INSERT INTO esg_audit_event (organization_id, actor_sub, action, entity_type, entity_id, created_at, chain_seq, prev_hash, event_hash, hash_version)
VALUES ('org-check', 'check', 'check', 'check', 'check', now(), 1, repeat('0', 64), repeat('0', 64), 1);
SQL
refused "a new table by carbonos_app" app "CREATE TABLE x (id int)"
refused "switching row-level security off" app "ALTER TABLE esg_facility DISABLE ROW LEVEL SECURITY"
refused "removing the append-only triggers" app "ALTER TABLE esg_report_snapshot DISABLE TRIGGER ALL"
refused "changing a locked report" app "UPDATE esg_report_snapshot SET content = '{}'"
refused "deleting audit events" app "SELECT set_config('app.organization_id', 'org-check', false); DELETE FROM esg_audit_event"
refused "turning the organization into a demonstration" app "SELECT set_config('app.organization_id', 'org-check', false); UPDATE esg_organization SET is_demo = true"
refused "deleting the organization behind its audit trail" app "SELECT set_config('app.organization_id', 'org-check', false); DELETE FROM esg_organization"
refused "becoming the migration role" app "SET ROLE carbonos_migrator"
echo "All role checks passed."
