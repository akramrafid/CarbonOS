"""
Two tables of the Decarbonization Studio (migration 0020). Both are append-only by trigger, and nothing in the ledger reads
them: a plan cannot enter a report. A changed assumption is a new version; the earlier decision stays as it was.
"""
from sqlalchemy import (JSON, CheckConstraint, Column, DateTime, ForeignKeyConstraint, Index, Integer, String, Text, UniqueConstraint,
                        event, DDL)

from .audit_chain import append_only_ddl
from .climate_tables import DATA_ORIGINS
from .database import EsgBase
from .ledger_models import _id, _in, _now, _org_fk

DECISIONS = ("ASSUMPTIONS_CHECKED", "RETURNED")


class DecarbScenario(EsgBase):
    """One version of a plan with its base year, its assumptions and its result."""
    __tablename__ = "esg_decarb_scenario"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_decarb_scenario_org_id"),
        UniqueConstraint("organization_id", "plan_key", "version", name="uq_esg_decarb_scenario_version"),
        ForeignKeyConstraint(["organization_id", "period_id"], ["esg_reporting_period.organization_id", "esg_reporting_period.id"],
                             name="fk_esg_decarb_scenario_period"),
        CheckConstraint("data_class = 'PLANNING_ONLY'", name="ck_esg_decarb_scenario_class"),
        CheckConstraint("version >= 1", name="ck_esg_decarb_scenario_version"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_decarb_scenario_origin"),
        Index("ix_esg_decarb_scenario_created", "organization_id", "created_at"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    plan_key = Column(String(36), nullable=False)  # the same for all versions of a plan
    version = Column(Integer, nullable=False)
    name = Column(String(120), nullable=False)
    note = Column(Text)
    period_id = Column(String(36), nullable=False)
    data_class = Column(String(20), nullable=False, default="PLANNING_ONLY")
    data_origin = Column(String(30), nullable=False)
    scenario_sha256 = Column(String(64), nullable=False)  # base year, assumptions, library, model and solver
    result_sha256 = Column(String(64), nullable=False)
    content = Column(JSON, nullable=False)  # {baseline, inputs, result}
    content_sha256 = Column(String(64), nullable=False)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)


class DecarbReview(EsgBase):
    """A second person looked at the assumptions of one version. It approves no reduction, no credit and no spending."""
    __tablename__ = "esg_decarb_review"
    __table_args__ = (
        UniqueConstraint("organization_id", "scenario_id", name="uq_esg_decarb_review_scenario"),
        ForeignKeyConstraint(["organization_id", "scenario_id"], ["esg_decarb_scenario.organization_id", "esg_decarb_scenario.id"],
                             name="fk_esg_decarb_review_scenario"),
        CheckConstraint(_in("decision", DECISIONS), name="ck_esg_decarb_review_decision"),
        CheckConstraint("reviewed_by <> prepared_by", name="ck_esg_decarb_review_two_people"),
    )

    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    scenario_id = Column(String(36), nullable=False)
    decision = Column(String(20), nullable=False)
    comment = Column(Text, nullable=False)
    prepared_by = Column(String(255), nullable=False)
    reviewed_by = Column(String(255), nullable=False)
    reviewed_at = Column(DateTime(timezone=True), default=_now, nullable=False)


def _protect(table, connection, **_):
    """Databases built with create_all (tests) get the same triggers as migrated ones."""
    for sql in append_only_ddl(connection.dialect.name, table.name):
        connection.execute(DDL(sql.replace("%", "%%")))


for _table in (DecarbScenario.__table__, DecarbReview.__table__):
    event.listen(_table, "after_create", _protect)
