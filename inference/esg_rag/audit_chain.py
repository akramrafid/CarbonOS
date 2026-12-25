"""
Append-only audit trail: database triggers plus one hash chain per organization.

Triggers reject UPDATE and DELETE on audit events and locked report snapshots, for every role, inside the database.
Only rows of a demonstration organization may be deleted (never changed), and a real organization can never be
turned into a demonstration one.

Each event stores its position in the organization's chain, the hash of the event before it and its own hash, so a
changed, removed, inserted or reordered event is found by `verify_chain`.

Limits, stated plainly: someone who can drop triggers (the table owner or a superuser) can rewrite the events and
recompute the chain. Removing the newest events leaves a shorter but valid chain. Both are detectable only against a
chain head stored elsewhere. Every locked report records the head at lock time; compare it with `verify_chain`.
"""
import datetime as dt
import hashlib
import json

from sqlalchemy import DDL, event, text

PLATFORM_CHAIN = "platform"  # events without an organization
GENESIS = "0" * 64
HASH_VERSION = 1            # written with the event
BACKFILLED = 0              # hashed by migration 0015 from rows that existed before: proves nothing about their past

PROTECTED_TABLES = ("esg_audit_event", "esg_report_snapshot")
_MESSAGE = "is append-only"


def trigger_ddl(dialect: str):
    """CREATE statements, in order. Used by migration 0015 and by metadata.create_all in tests."""
    out = []
    if dialect == "sqlite":
        for t in PROTECTED_TABLES:
            out.append(f"CREATE TRIGGER trg_{t}_no_update BEFORE UPDATE ON {t} "
                       f"BEGIN SELECT RAISE(ABORT, '{t} {_MESSAGE}'); END")
            out.append(f"CREATE TRIGGER trg_{t}_no_delete BEFORE DELETE ON {t} WHEN NOT EXISTS "
                       "(SELECT 1 FROM esg_organization o WHERE o.id = OLD.organization_id AND o.is_demo) "
                       f"BEGIN SELECT RAISE(ABORT, '{t} {_MESSAGE}'); END")
        out.append("CREATE TRIGGER trg_esg_organization_demo_fixed BEFORE UPDATE OF is_demo ON esg_organization "
                   "WHEN NEW.is_demo AND NOT OLD.is_demo "
                   "BEGIN SELECT RAISE(ABORT, 'a real organization cannot become a demo'); END")
    elif dialect == "postgresql":
        out.append(f"""
CREATE FUNCTION esg_append_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN  -- OLD does not exist for TRUNCATE
    IF EXISTS (SELECT 1 FROM esg_organization o WHERE o.id = OLD.organization_id AND o.is_demo) THEN
      RETURN OLD;
    END IF;
  END IF;
  RAISE EXCEPTION '% {_MESSAGE}', TG_TABLE_NAME USING ERRCODE = 'restrict_violation';
END $$""")
        out.append("""
CREATE FUNCTION esg_demo_flag_fixed() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.is_demo AND NOT OLD.is_demo THEN
    RAISE EXCEPTION 'a real organization cannot become a demo' USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END $$""")
        for t in PROTECTED_TABLES:
            out.append(f"CREATE TRIGGER trg_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                       "FOR EACH ROW EXECUTE FUNCTION esg_append_only()")
            out.append(f"CREATE TRIGGER trg_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                       "FOR EACH STATEMENT EXECUTE FUNCTION esg_append_only()")
        out.append("CREATE TRIGGER trg_esg_organization_demo_fixed BEFORE UPDATE OF is_demo ON esg_organization "
                   "FOR EACH ROW EXECUTE FUNCTION esg_demo_flag_fixed()")
    else:
        raise NotImplementedError(f"append-only triggers are not defined for {dialect}")
    return out


def drop_trigger_ddl(dialect: str):
    names = [(f"trg_{t}_{s}", t) for t in PROTECTED_TABLES
             for s in (("no_update", "no_delete") if dialect == "sqlite" else ("append_only", "no_truncate"))]
    names.append(("trg_esg_organization_demo_fixed", "esg_organization"))
    if dialect == "sqlite":
        return [f"DROP TRIGGER IF EXISTS {n}" for n, _ in names]
    return [f"DROP TRIGGER IF EXISTS {n} ON {t}" for n, t in names] + [
        "DROP FUNCTION IF EXISTS esg_append_only()", "DROP FUNCTION IF EXISTS esg_demo_flag_fixed()"]


# Since 0016. A calculation is evidence for the report locked from it, and a factor is evidence for both.
CALCULATION_TABLES = ("esg_calculation_run", "esg_calculation_line")
FACTOR_LIFECYCLE_COLUMNS = ("status", "approved_by", "approved_at", "reviewed_by", "review_comment", "superseded_by_id",
                            "retire_requested_by", "retire_requested_at", "retire_reason", "retired_by", "retired_at")
FACTOR_CONTENT_COLUMNS = (
    "id", "organization_id", "family", "version", "activity_type", "unit", "kgco2e_per_unit", "region", "gwp_basis",
    "method", "factor_kind", "provenance_class", "gas_components", "uncertainty_pct", "valid_from", "valid_to",
    "source_publisher", "source_document", "source_url", "source_table_ref", "source_file_sha256", "source_page_number",
    "source_year", "source_version", "methodology", "uncertainty_source", "correlations", "licence_note", "is_custom",
    "created_by", "created_at")
_NOT_DEMO = "NOT EXISTS (SELECT 1 FROM esg_organization o WHERE o.id = OLD.organization_id AND o.is_demo)"
# A factor only moves forward: DRAFT to APPROVED or REJECTED, APPROVED to SUPERSEDED or RETIRED, SUPERSEDED to RETIRED.
_BACKWARDS = ("NEW.status <> OLD.status AND NOT ((OLD.status = 'DRAFT' AND NEW.status IN ('APPROVED','REJECTED')) OR "
              "(OLD.status = 'APPROVED' AND NEW.status IN ('SUPERSEDED','RETIRED')) OR "
              "(OLD.status = 'SUPERSEDED' AND NEW.status = 'RETIRED'))")


def ledger_trigger_ddl(dialect: str):
    """Calculations are never edited; a factor's content is fixed from its first decision on. Used by migration 0016."""
    out = []
    if dialect == "sqlite":
        changed = " OR ".join(f"NEW.{c} IS NOT OLD.{c}" for c in FACTOR_CONTENT_COLUMNS)
        for t in CALCULATION_TABLES:
            out.append(f"CREATE TRIGGER trg_{t}_no_update BEFORE UPDATE ON {t} "
                       f"BEGIN SELECT RAISE(ABORT, '{t} {_MESSAGE}'); END")
            out.append(f"CREATE TRIGGER trg_{t}_no_delete BEFORE DELETE ON {t} WHEN {_NOT_DEMO} "
                       f"BEGIN SELECT RAISE(ABORT, '{t} {_MESSAGE}'); END")
        out.append("CREATE TRIGGER trg_esg_factor_fixed BEFORE UPDATE ON esg_emission_factor "
                   f"WHEN (OLD.status <> 'DRAFT' AND ({changed})) OR ({_BACKWARDS}) "
                   "BEGIN SELECT RAISE(ABORT, 'a decided emission factor cannot be changed'); END")
        out.append("CREATE TRIGGER trg_esg_factor_kept BEFORE DELETE ON esg_emission_factor "
                   f"WHEN OLD.status <> 'DRAFT' AND {_NOT_DEMO} "
                   "BEGIN SELECT RAISE(ABORT, 'a decided emission factor cannot be deleted'); END")
        return out
    changed = " OR ".join(f"NEW.{c}::text IS DISTINCT FROM OLD.{c}::text" for c in FACTOR_CONTENT_COLUMNS)
    out.append(f"""
CREATE FUNCTION esg_factor_fixed() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF TG_OP = 'DELETE' THEN
    IF OLD.status <> 'DRAFT' AND {_NOT_DEMO} THEN
      RAISE EXCEPTION 'a decided emission factor cannot be deleted' USING ERRCODE = 'restrict_violation';
    END IF;
    RETURN OLD;
  END IF;
  IF (OLD.status <> 'DRAFT' AND ({changed})) OR ({_BACKWARDS}) THEN
    RAISE EXCEPTION 'a decided emission factor cannot be changed' USING ERRCODE = 'restrict_violation';
  END IF;
  RETURN NEW;
END $$""")
    for t in CALCULATION_TABLES:
        out.append(f"CREATE TRIGGER trg_{t}_append_only BEFORE UPDATE OR DELETE ON {t} "
                   "FOR EACH ROW EXECUTE FUNCTION esg_append_only()")
        out.append(f"CREATE TRIGGER trg_{t}_no_truncate BEFORE TRUNCATE ON {t} "
                   "FOR EACH STATEMENT EXECUTE FUNCTION esg_append_only()")
    out.append("CREATE TRIGGER trg_esg_factor_fixed BEFORE UPDATE OR DELETE ON esg_emission_factor "
               "FOR EACH ROW EXECUTE FUNCTION esg_factor_fixed()")
    return out


def drop_ledger_trigger_ddl(dialect: str):
    if dialect == "sqlite":
        names = [f"trg_{t}_{s}" for t in CALCULATION_TABLES for s in ("no_update", "no_delete")]
        return [f"DROP TRIGGER IF EXISTS {n}" for n in names + ["trg_esg_factor_fixed", "trg_esg_factor_kept"]]
    return [f"DROP TRIGGER IF EXISTS trg_{t}_{s} ON {t}" for t in CALCULATION_TABLES for s in ("append_only", "no_truncate")] + [
        "DROP TRIGGER IF EXISTS trg_esg_factor_fixed ON esg_emission_factor", "DROP FUNCTION IF EXISTS esg_factor_fixed()"]


def append_only_ddl(dialect: str, table: str):
    """The same protection for one more table with an organization_id. On PostgreSQL the function exists since 0015."""
    if dialect == "sqlite":
        return [f"CREATE TRIGGER trg_{table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT, '{table} {_MESSAGE}'); END",
                f"CREATE TRIGGER trg_{table}_no_delete BEFORE DELETE ON {table} WHEN {_NOT_DEMO} "
                f"BEGIN SELECT RAISE(ABORT, '{table} {_MESSAGE}'); END"]
    return [f"CREATE TRIGGER trg_{table}_append_only BEFORE UPDATE OR DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION esg_append_only()",
            f"CREATE TRIGGER trg_{table}_no_truncate BEFORE TRUNCATE ON {table} FOR EACH STATEMENT EXECUTE FUNCTION esg_append_only()"]


def install_on_create_all(metadata):
    """Give databases built with create_all (tests) the same protection as migrated ones."""
    @event.listens_for(metadata, "after_create")
    def _create(target, connection, tables=None, **_):
        if tables and {t.name for t in tables} >= set(PROTECTED_TABLES):
            for sql in trigger_ddl(connection.dialect.name) + ledger_trigger_ddl(connection.dialect.name):
                connection.execute(DDL(sql.replace("%", "%%")))


# --- hashing -------------------------------------------------------------------------------------

def _utc(value) -> str:
    if isinstance(value, str):
        value = dt.datetime.fromisoformat(value)
    if value.tzinfo is not None:  # SQLite returns naive UTC, PostgreSQL returns an aware value
        value = value.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return value.isoformat(timespec="microseconds") + "Z"


def event_hash(e: dict) -> str:
    """SHA-256 over canonical JSON of the event and its place in the chain."""
    body = {k: e[k] for k in ("organization_id", "chain_seq", "prev_hash", "hash_version", "actor_sub", "action",
                              "entity_type", "entity_id", "data")}
    body["created_at"] = _utc(e["created_at"])
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def lock(db, organization_id):
    """Hold the organization's chain until this transaction ends."""
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"),
                   {"k": f"esg-audit:{organization_id or PLATFORM_CHAIN}"})
        return
    # SQLite takes its write lock at the first INSERT, which is after the end of the chain has been read. Take it now,
    # or two requests read the same end and the second one fails.
    connection = db.connection().connection.driver_connection
    if not connection.in_transaction:
        connection.execute("BEGIN IMMEDIATE")


def append(db, model, **fields):
    """Add one event at the end of its organization's chain. Writers to one chain take turns until they commit."""
    org = fields.get("organization_id")
    db.flush()
    lock(db, org)
    last = db.query(model.chain_seq, model.event_hash).filter(
        model.organization_id == org if org else model.organization_id.is_(None)
    ).order_by(model.chain_seq.desc()).first()
    row = dict(fields, chain_seq=(last[0] if last else 0) + 1, prev_hash=last[1] if last else GENESIS,
               hash_version=HASH_VERSION, created_at=dt.datetime.now(dt.timezone.utc))
    ev = model(**row, event_hash=event_hash(row))
    db.add(ev)
    db.flush()
    return ev


def chain_head(db, model, organization_id):
    last = db.query(model.chain_seq, model.event_hash).filter(model.organization_id == organization_id) \
        .order_by(model.chain_seq.desc()).first()
    return {"sequence": last[0], "event_hash": last[1]} if last else {"sequence": 0, "event_hash": GENESIS}


def verify_events(events) -> dict:
    """Check events (dicts, oldest first). The first problem found is reported; nothing is repaired."""
    prev, seq, backfilled = GENESIS, 0, 0
    for e in events:
        seq += 1
        problem = ("event missing, inserted or reordered" if e["chain_seq"] != seq else
                   "link to the previous event is broken" if e["prev_hash"] != prev else
                   "event content was changed" if event_hash(e) != e["event_hash"] else None)
        if problem:
            return {"valid": False, "events_checked": seq, "problem": problem, "at_sequence": e["chain_seq"]}
        backfilled += e["hash_version"] == BACKFILLED
        prev = e["event_hash"]
    return {"valid": True, "events_checked": seq, "head": {"sequence": seq, "event_hash": prev},
            "events_recorded_before_chaining": backfilled}


FIELDS = ("organization_id", "chain_seq", "prev_hash", "event_hash", "hash_version", "actor_sub", "action",
          "entity_type", "entity_id", "data", "created_at")


def as_dict(e) -> dict:
    return {**{k: getattr(e, k) for k in FIELDS}, "created_at": _utc(e.created_at)}


def verify_chain(db, model, organization_id) -> dict:
    rows = db.query(model).filter(model.organization_id == organization_id).order_by(model.chain_seq, model.id)
    return verify_events({k: getattr(r, k) for k in FIELDS} for r in rows.yield_per(500))


