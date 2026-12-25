-- Once, for a database whose tables belong to an administrator: give them, and their trigger functions, to carbonos_migrator.
--   psql -v ON_ERROR_STOP=1 -f scripts/db/hand_over.sql <database address of the administrator>
-- Run scripts/db/create_roles.sql first. Tables of the Django service and of extensions are left alone.
BEGIN;
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND (tablename ~ '^(esg_|carbon_|dmrv_|biochar_|forestry_|solar_)'
           OR tablename IN ('farmers_ai_analysisjob', 'farmers_ai_carbonalert', 'farmers_ai_carbonreport', 'farmers_ai_carbonresult',
                            'farmers_ai_satellitelayer', 'farmers_ai_uploadedboundary')) LOOP
    EXECUTE format('ALTER TABLE public.%I OWNER TO carbonos_migrator', r.tablename);
  END LOOP;
  FOR r IN SELECT DISTINCT p.oid::regprocedure AS f FROM pg_proc p JOIN pg_trigger t ON t.tgfoid = p.oid
           JOIN pg_class c ON c.oid = t.tgrelid WHERE NOT t.tgisinternal AND c.relname ~ '^esg_' LOOP
    EXECUTE format('ALTER FUNCTION %s OWNER TO carbonos_migrator', r.f);
  END LOOP;
END $$;
COMMIT;
