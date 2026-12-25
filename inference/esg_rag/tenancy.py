"""
Tenant isolation inside PostgreSQL: row-level security with the tenant set per transaction.

The application filters every query by organization. This is the second lock: if a query ever forgets the filter, the
database still returns only the rows of the organization the request was authorized for.

* `bind(db, ...)` records who the request is for. The values come from the verified token and the membership row, never
  from a header or body. They are set with set_config(..., is_local => true) at the start of every transaction, so
  nothing survives on a pooled connection. Without them every tenant table is empty.
* Policies apply to every role except the tables' owner, superusers and BYPASSRLS roles. The service therefore runs as
  a separate role (`carbonos_app`) that owns nothing, and `check_runtime_role` refuses to start production with more.
* Global rows (organization_id NULL: published factors, bill layouts) are readable by all, writable by operators only.

SQLite has no row-level security. It is used for development and the offline demonstration on one machine only; there
the application filters are the only isolation. The satellite (dMRV) tables are not covered: they have their own access
model and are not part of the accounting ledger.
"""
import os

from functools import lru_cache

from sqlalchemy import event, select, text
from sqlalchemy.orm import Session, with_loader_criteria

SETTINGS = ("organization_id", "user_sub", "invitation_sha256", "operator", "demo_maintenance", "document_worker", "facilities", "meter_watcher")
OWNED = (  # organization_id NOT NULL
    "esg_legal_entity", "esg_facility", "esg_facility_ownership", "esg_equipment", "esg_equipment_event",
    "esg_gas_certificate", "esg_contractual_instrument", "esg_reporting_period", "esg_activity_record",
    "esg_scope3_record", "esg_calculation_run", "esg_calculation_line", "esg_report_snapshot",
    "esg_period_restatement_request", "esg_base_year_policy", "esg_base_year_change", "esg_base_year_restatement",
    "esg_metric_observation", "esg_disclosure_response", "esg_bill", "esg_bill_value",
    "esg_evidence_document", "esg_climate_forecast", "esg_climate_alert",
    "esg_decarb_scenario", "esg_decarb_review", "esg_compliance_record", "esg_compliance_review", "esg_supplier_link", "esg_supplier_request",
    "esg_supplier_submission", "esg_supplier_decision", "esg_supplier_share", "esg_supplier_proposal", "esg_geo_record", "esg_geo_review",
    "esg_device", "esg_meter_point", "esg_meter_setting", "esg_meter_event", "esg_device_key", "esg_calibration", "esg_reading_batch", "esg_reading", "esg_incident",
    "esg_facility_assignment", "esg_meter_watch", "esg_meter_watch_run", "esg_notice", "esg_retention_policy", "esg_archive",
    "esg_carbon_project", "esg_carbon_record", "esg_carbon_event", "esg_carbon_lot", "esg_carbon_entry", "esg_carbon_grant", "esg_carbon_opinion")
SHARED = ("esg_emission_factor", "esg_bill_parameter", "esg_bill_profile")  # organization_id NULL = for everybody
DOCUMENTS = ("esg_rag_document", "esg_rag_querylog")  # tenant_id; the global corpora have fixed owners
GLOBAL_DOCUMENT_OWNERS = ("global_regulatory", "global_ef")
APPEND_ONLY = ("esg_audit_event", "esg_report_snapshot", "esg_calculation_run", "esg_calculation_line",
               "esg_climate_forecast", "esg_decarb_scenario", "esg_decarb_review", "esg_compliance_record", "esg_compliance_review",
               "esg_supplier_request", "esg_supplier_submission", "esg_supplier_decision", "esg_supplier_proposal", "esg_geo_record", "esg_geo_review",
               "esg_meter_point", "esg_meter_setting", "esg_meter_event", "esg_calibration", "esg_reading_batch", "esg_reading",
               "esg_meter_watch_run", "esg_archive", "esg_carbon_project", "esg_carbon_record", "esg_carbon_event", "esg_carbon_lot", "esg_carbon_entry", "esg_carbon_opinion")
OTHERS = ("esg_organization", "esg_membership", "esg_invitation", "esg_audit_event", "esg_rag_chunk")
PROTECTED = OWNED + SHARED + DOCUMENTS + OTHERS
READ_ONLY = ("esg_emission_factors", "esg_alembic_version")
APP_ROLE = "carbonos_app"
_KEY = "esg_tenancy"
# People who are limited to facilities (esg_membership.facility_access). Tables with the facility in a column, and tables that follow
# another one. A row without a facility belongs to the whole organization and is hidden from them.
BY_FACILITY = {"esg_facility": "id", **{t: "facility_id" for t in (
    "esg_device", "esg_meter_point", "esg_incident", "esg_evidence_document", "esg_activity_record", "esg_bill", "esg_equipment", "esg_facility_ownership",
    "esg_facility_assignment", "esg_meter_watch", "esg_meter_watch_run", "esg_notice", "esg_archive", "esg_carbon_project")}}
BY_PARENT = {"esg_meter_setting": ("point_id", "esg_meter_point"), "esg_reading": ("point_id", "esg_meter_point"), "esg_device_key": ("device_id", "esg_device"),
             "esg_calibration": ("device_id", "esg_device"), "esg_reading_batch": ("device_id", "esg_device"),
             "esg_bill_value": ("bill_id", "esg_bill"), "esg_equipment_event": ("equipment_id", "esg_equipment"),
             **{t: ("project_id", "esg_carbon_project") for t in ("esg_carbon_record", "esg_carbon_event", "esg_carbon_lot", "esg_carbon_entry", "esg_carbon_grant", "esg_carbon_opinion")}}


def _apply(connection, values: dict) -> None:
    if connection.dialect.name == "postgresql":
        connection.execute(text("SELECT " + ", ".join(f"set_config('app.{k}', :{k}, true)" for k in SETTINGS)),
                           {k: values.get(k) or "" for k in SETTINGS})


def bind(db: Session, **values) -> None:
    """Set who this session acts for, now and in every later transaction. Settings that are not named are cleared."""
    unknown = set(values) - set(SETTINGS)
    if unknown:
        raise ValueError(f"Unknown tenancy setting(s): {sorted(unknown)}")
    db.info[_KEY] = values
    if db.in_transaction():
        _apply(db.connection(), values)


def enter(db: Session, organization_id: str) -> None:
    """Switch the session to an organization this service has just created or verified."""
    bind(db, **{**db.info.get(_KEY, {}), "organization_id": organization_id})


def limit(db: Session, facilities) -> None:
    """Narrow the session to these facilities, possibly to none. There is no way to widen it again within a request."""
    known = db.info.get(_KEY, {})
    bind(db, **{**known, "facilities": "|" + "".join(f"{f}|" for f in sorted(facilities))})


@event.listens_for(Session, "do_orm_execute")
def _only_these_facilities(state):
    """The filter of the application, for every query of a limited session, whoever wrote it. Row-level security is the second lock."""
    marked = state.session.info.get(_KEY, {}).get("facilities")
    if marked and (state.is_select or state.is_update or state.is_delete):
        state.statement = state.statement.options(*_criteria(tuple(marked.strip("|").split("|"))))


@lru_cache(maxsize=256)
def _criteria(facilities):
    # A program of its own, such as the timer, loads only what it uses. The filter needs every table, or it cannot be made.
    from . import carbon_tables, climate_tables, compliance_tables, decarb_tables, geo_tables, ledger_models, meter_tables, models as _models  # noqa: F401
    from .database import EsgBase
    models = {m.class_.__tablename__: m.class_ for m in EsgBase.registry.mappers}
    out = [with_loader_criteria(models[t], getattr(models[t], column).in_(facilities), include_aliases=True) for t, column in BY_FACILITY.items()]
    for t, (column, parent) in BY_PARENT.items():
        p = models[parent].__table__
        out.append(with_loader_criteria(models[t], getattr(models[t], column).in_(select(p.c.id).where(p.c.facility_id.in_(facilities))), include_aliases=True))
    return out


@event.listens_for(Session, "after_begin")
def _set_tenant(session, transaction, connection):
    if _KEY in session.info:  # a session without a binding keeps the empty settings: it sees no tenant row
        _apply(connection, session.info[_KEY])


# --- policies ------------------------------------------------------------------------------------

_ORG = "nullif(current_setting('app.organization_id', true), '')"
_SUB = "nullif(current_setting('app.user_sub', true), '')"
_INVITE = "nullif(current_setting('app.invitation_sha256', true), '')"
_OPERATOR = "current_setting('app.operator', true) = '1'"
_MAINTENANCE = "current_setting('app.demo_maintenance', true) = '1'"
_WORKER = "current_setting('app.document_worker', true) = '1'"
_WATCHER = "current_setting('app.meter_watcher', true) = '1'"
_LIMIT = "(SELECT coalesce(current_setting('app.facilities', true), ''))"  # a subquery, so that PostgreSQL asks once and not for every reading
_GLOBAL_DOCS = "tenant_id IN ('" + "','".join(GLOBAL_DOCUMENT_OWNERS) + "')"


def policies():
    """[(table, name, command, USING, WITH CHECK)]"""
    own = f"organization_id = {_ORG}"
    out = [(t, "tenant", "ALL", own, own) for t in OWNED]
    for t in SHARED + ("esg_audit_event",):
        operator = f"organization_id IS NULL AND {_OPERATOR}"
        out.append((t, "tenant", "ALL", own, own))
        out.append((t, "operator", "ALL", operator, operator))
    out += [(t, "global_read", "SELECT", "organization_id IS NULL", None) for t in SHARED]
    out.append(("esg_organization", "tenant", "ALL", f"id = {_ORG}", f"id = {_ORG}"))
    # Which organizations am I in? Asked before one is chosen. esg_membership's own policy limits the subquery to
    # this person's rows.
    out.append(("esg_organization", "member_read", "SELECT", "archived_at IS NULL AND EXISTS (SELECT 1 FROM esg_membership m "
                f"WHERE m.organization_id = esg_organization.id AND m.user_sub = {_SUB})", None))
    out.append(("esg_organization", "own_demo_read", "SELECT", f"is_demo AND created_by_sub = {_SUB}", None))
    out.append(("esg_organization", "demo_maintenance_read", "SELECT", f"is_demo AND {_MAINTENANCE}", None))
    out.append(("esg_membership", "tenant", "ALL", own, own))
    out.append(("esg_membership", "own_read", "SELECT", f"user_sub = {_SUB}", None))
    # Two operators who approve each other's shared factors must be two people. That check compares their verified emails,
    # which are stored on memberships in any organization.
    out.append(("esg_membership", "operator_read", "SELECT", _OPERATOR, None))
    out.append(("esg_invitation", "tenant", "ALL", own, own))
    out.append(("esg_invitation", "holder_read", "SELECT", f"token_sha256 = {_INVITE}", None))
    out.append(("esg_invitation", "holder_accept", "UPDATE", f"token_sha256 = {_INVITE}", f"token_sha256 = {_INVITE}"))
    # The supplier network. Two organizations, and neither enters the other: each policy opens one table for one side, for
    # reading, and only through a relationship that is active now. The subqueries run under these same policies.
    supplier = f"supplier_organization_id = {_ORG}"
    out.append(("esg_supplier_link", "supplier_read", "SELECT", supplier, None))
    out.append(("esg_supplier_link", "supplier_end", "UPDATE", f"{supplier} AND status = 'ACTIVE'", f"{supplier} AND status = 'REVOKED'"))
    out.append(("esg_supplier_link", "holder_read", "SELECT", f"token_sha256 = {_INVITE}", None))
    out.append(("esg_supplier_link", "holder_answer", "UPDATE", f"token_sha256 = {_INVITE} AND status = 'INVITED'",
                f"token_sha256 = {_INVITE} AND {supplier} AND status IN ('ACTIVE','DECLINED')"))
    linked = "EXISTS (SELECT 1 FROM esg_supplier_link l WHERE l.id = {0}.link_id AND l.status = 'ACTIVE' AND l.{1} = " + _ORG + ")"
    for t in ("esg_supplier_request", "esg_supplier_decision"):  # the buyer's rows, read by the supplier they concern
        out.append((t, "supplier_read", "SELECT", linked.format(t, "supplier_organization_id"), None))
    for t, more in (("esg_supplier_submission", ""), ("esg_supplier_share", " AND revoked_at IS NULL")):  # and the other way round
        out.append((t, "buyer_read", "SELECT", f"buyer_organization_id = {_ORG}{more} AND " + linked.format(t, "organization_id"), None))
    # The outside reviewer of a carbon project: reads the one file named in an open invitation, and nothing else of the owner.
    mine = f"reviewer_organization_id = {_ORG}"
    out.append(("esg_carbon_grant", "reviewer_read", "SELECT", mine, None))
    out.append(("esg_carbon_grant", "reviewer_end", "UPDATE", f"{mine} AND status = 'ACTIVE'", f"{mine} AND status = 'ENDED'"))
    out.append(("esg_carbon_grant", "holder_read", "SELECT", f"token_sha256 = {_INVITE}", None))
    out.append(("esg_carbon_grant", "holder_answer", "UPDATE", f"token_sha256 = {_INVITE} AND status = 'INVITED'", f"token_sha256 = {_INVITE} AND {mine} AND status IN ('ACTIVE','DECLINED')"))
    out.append(("esg_carbon_record", "reviewer_read", "SELECT", "kind = 'DOSSIER' AND EXISTS (SELECT 1 FROM esg_carbon_grant g WHERE g.dossier_id = esg_carbon_record.id "
                f"AND g.status = 'ACTIVE' AND g.expires_at > now() AND g.reviewer_organization_id = {_ORG})", None))
    out.append(("esg_carbon_opinion", "owner_read", "SELECT", f"owner_organization_id = {_ORG}", None))
    # A gateway has no membership. The hash of its key opens one row, for reading; the organization comes from that row.
    out.append(("esg_device_key", "holder_read", "SELECT", f"key_sha256 = {_INVITE}", None))
    # The reading service must see which organization has a file waiting. It then enters that organization to do the work.
    out.append(("esg_evidence_document", "queue_read", "SELECT", f"status IN ('UPLOADED','PROCESSING') AND {_WORKER}", None))
    # The watcher sees which facility is due, and nothing else, before it enters that organization.
    out.append(("esg_meter_watch", "due_read", "SELECT", f"enabled AND {_WATCHER}", None))
    for t in DOCUMENTS:
        out.append((t, "tenant", "ALL", f"tenant_id = {_ORG}", f"tenant_id = {_ORG}"))
        out.append((t, "operator", "ALL", f"{_GLOBAL_DOCS} AND {_OPERATOR}", f"{_GLOBAL_DOCS} AND {_OPERATOR}"))
    out.append(("esg_rag_document", "global_read", "SELECT", _GLOBAL_DOCS, None))
    # Chunks follow their document, whose own policies apply inside this subquery.
    chunk = "EXISTS (SELECT 1 FROM esg_rag_document d WHERE d.id = esg_rag_chunk.document_id%s)"
    writable = chunk % f" AND (d.tenant_id = {_ORG} OR (d.{_GLOBAL_DOCS} AND {_OPERATOR}))"
    out.append(("esg_rag_chunk", "read", "SELECT", chunk % "", None))
    out.append(("esg_rag_chunk", "write", "ALL", writable, writable))
    return out


def facility_policies():
    """[(table, rule)] on top of the others (RESTRICTIVE): who is limited to facilities sees and writes only there."""
    own = [(t, f"{_LIMIT} = '' OR position('|' || {column} || '|' in {_LIMIT}) > 0") for t, column in BY_FACILITY.items()]
    return own + [(t, f"{_LIMIT} = '' OR {column} IN (SELECT id FROM {parent})") for t, (column, parent) in BY_PARENT.items()]


# Serial numbers are compared over the whole organization, so a block is written only by somebody who sees all of them.
WRITTEN_BY_WHOLE = ("esg_carbon_lot",)


def facility_policy_ddl(only):
    """For the given tables: a migration names those that exist at its revision."""
    return [f"CREATE POLICY facility ON {t} AS RESTRICTIVE FOR ALL USING ({rule}) WITH CHECK ({_LIMIT + " = ''" if t in WRITTEN_BY_WHOLE else rule})" for t, rule in facility_policies() if t in only]


def policy_ddl(only=PROTECTED):
    """Statements for the given tables: a migration names the tables that exist at its revision."""
    out = [f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY" for t in PROTECTED if t in only]
    for table, name, command, using, check in policies():
        if table not in only:
            continue
        out.append(f"CREATE POLICY {name} ON {table} FOR {command} USING ({using})"
                   + (f" WITH CHECK ({check})" if check else ""))
    return out


def drop_policy_ddl(only=PROTECTED):
    return [f"DROP POLICY IF EXISTS {name} ON {table}" for table, name, *_ in policies() if table in only] + [
        f"ALTER TABLE {t} DISABLE ROW LEVEL SECURITY" for t in PROTECTED if t in only]


def grant_ddl(role: str = APP_ROLE):
    """Least privilege for the service: rows of the ESG tables, no schema change, no TRUNCATE, no edit of evidence."""
    if not role.replace("_", "").isalnum():
        raise ValueError("Role names may hold letters, digits and underscores only")
    everything = PROTECTED + READ_ONLY
    out = [f"GRANT USAGE ON SCHEMA public TO {role}", f"REVOKE ALL ON {', '.join(everything)} FROM {role}"]
    for t in PROTECTED:
        verbs = "SELECT, INSERT, DELETE" if t in APPEND_ONLY else "SELECT, INSERT, UPDATE, DELETE"
        out.append(f"GRANT {verbs} ON {t} TO {role}")  # DELETE: triggers allow it for demonstration rows only
    out += [f"GRANT SELECT ON {t} TO {role}" for t in READ_ONLY]
    out += [f"GRANT USAGE ON SEQUENCE {t}_id_seq TO {role}" for t in ("esg_audit_event", "esg_bill_value", "esg_calculation_line")]
    return out


def dmrv_grant_ddl(tables, role: str = APP_ROLE):
    """Row rights on the satellite tables for the full service, which serves both. They have no row-level security."""
    names = sorted(set(tables) - set(PROTECTED + READ_ONLY))
    return [f"GRANT SELECT, INSERT, UPDATE, DELETE ON {', '.join(names)} TO {role}", f"GRANT SELECT ON carbon_alembic_version TO {role}",
            "DO $$ DECLARE s text; BEGIN FOR s IN SELECT pg_get_serial_sequence(quote_ident(table_name), column_name) "
            "FROM information_schema.columns WHERE table_schema = 'public' AND table_name = ANY (ARRAY["
            + ", ".join(f"'{n}'" for n in names) + "]) LOOP IF s IS NOT NULL THEN EXECUTE 'GRANT USAGE ON SEQUENCE ' || s || "
            f"' TO {role}'; END IF; END LOOP; END $$"]


# --- start-up checks -----------------------------------------------------------------------------

def runtime_role_problems(connection) -> list:
    """Why the role of this connection must not serve requests; empty when it may."""
    if connection.dialect.name != "postgresql":
        return ["the database has no row-level security"]
    problems = []
    name, superuser, bypass, creates = connection.execute(text(
        "SELECT rolname, rolsuper, rolbypassrls, rolcreaterole FROM pg_roles WHERE rolname = current_user")).one()
    if superuser or bypass or creates:
        problems.append(f"role {name} is a superuser, bypasses row-level security or can create roles")
    owned = connection.execute(text(
        "SELECT count(*) FROM pg_class WHERE relkind = 'r' AND relname = ANY(:t) AND pg_has_role(current_user, relowner, 'MEMBER')"),
        {"t": list(PROTECTED)}).scalar()
    if owned:
        problems.append(f"role {name} owns {owned} tenant table(s), so their policies do not apply to it")
    open_tables = connection.execute(text(
        "SELECT relname FROM pg_class WHERE relkind = 'r' AND relname = ANY(:t) AND NOT relrowsecurity ORDER BY 1"),
        {"t": list(PROTECTED)}).scalars().all()
    if open_tables:
        problems.append(f"row-level security is off on {', '.join(open_tables)}")
    return problems


def check_runtime_role(connection) -> None:
    problems = runtime_role_problems(connection)
    if problems and os.getenv("ESG_ENV") == "production":
        raise RuntimeError("Unsafe database role for the service: " + "; ".join(problems)
                           + ". Run migrations with the migration role and the service with the application role")
