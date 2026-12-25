-- Database roles for the CarbonOS ESG service. Run once per cluster as an administrator:
--   psql -v db=carbonos -f scripts/db/create_roles.sql postgres
-- Then set the passwords outside version control:  \password carbonos_migrator   \password carbonos_app
--
-- carbonos_migrator owns the tables and runs `python -m esg_rag.database`. Nothing else connects as it.
-- carbonos_app serves requests. It owns nothing, so row-level security applies to it, and it cannot change the schema.
CREATE ROLE carbonos_migrator LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE;
CREATE ROLE carbonos_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE NOINHERIT CONNECTION LIMIT 60;
REVOKE CONNECT ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO carbonos_migrator, carbonos_app;
\connect :"db"
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO carbonos_migrator;
