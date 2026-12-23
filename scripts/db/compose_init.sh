#!/bin/sh
# Runs once, when the PostgreSQL container starts with an empty volume: the roles of create_roles.sql with their
# passwords, and a separate database for the Django service. Repeats nothing; stops at the first error.
set -eu
admin() { psql -v ON_ERROR_STOP=1 -q --username "$POSTGRES_USER" "$@"; }
admin --dbname postgres -v db="$POSTGRES_DB" -f "${CREATE_ROLES_SQL:-/scripts/create_roles.sql}"
# \getenv keeps the passwords out of the process list.
admin --dbname postgres <<'SQL'
\getenv migrator MIGRATOR_DB_PASSWORD
\getenv app APP_DB_PASSWORD
\getenv web WEB_DB_PASSWORD
ALTER ROLE carbonos_migrator PASSWORD :'migrator';
ALTER ROLE carbonos_app PASSWORD :'app';
CREATE ROLE carbonos_web LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE PASSWORD :'web';
CREATE DATABASE carbonos_web OWNER carbonos_web;
REVOKE CONNECT ON DATABASE carbonos_web FROM PUBLIC;
SQL
