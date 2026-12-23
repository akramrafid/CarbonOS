"""Climate Intelligence: saved forecasts and alerts

Two new tables. No existing table, value or total is changed, and no ledger table refers to them.

Refuses to downgrade while a saved forecast or alert exists: the older schema cannot hold it.

Revision ID: 0019
Revises: 0018
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None

FORECAST, ALERT = 'esg_climate_forecast', 'esg_climate_alert'
ORIGINS = "data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')"


def upgrade():
    ts = lambda name, **kw: sa.Column(name, sa.DateTime(timezone=True), **kw)
    s = lambda name, n, **kw: sa.Column(name, sa.String(n), **kw)
    number = lambda name: sa.Column(name, sa.Float())
    org = lambda: sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False)
    facility = lambda table: sa.ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'],
                                                     name=f'fk_{table}_facility')
    op.create_table(
        FORECAST,
        s('id', 36, primary_key=True), org(), s('facility_id', 36), s('target', 60, nullable=False),
        sa.Column('horizon', sa.Integer(), nullable=False), sa.Column('last_month', sa.Date(), nullable=False),
        s('model_id', 60, nullable=False), s('model_version', 80, nullable=False), s('data_sha256', 64, nullable=False),
        s('data_origin', 30, nullable=False), s('request_sha256', 64, nullable=False), sa.Column('content', sa.JSON(), nullable=False),
        s('content_sha256', 64, nullable=False), s('created_by', 255, nullable=False), ts('created_at', nullable=False),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_climate_forecast_org_id'),
        sa.UniqueConstraint('organization_id', 'request_sha256', name='uq_esg_climate_forecast_request'),
        facility(FORECAST),
        sa.CheckConstraint('horizon IN (1, 3, 6, 12)', name='ck_esg_climate_forecast_horizon'),
        sa.CheckConstraint(ORIGINS, name='ck_esg_climate_forecast_origin'))
    op.create_index(f'ix_{FORECAST}_created', FORECAST, ['organization_id', 'created_at'])
    op.create_table(
        ALERT,
        s('id', 36, primary_key=True), org(), s('facility_id', 36, nullable=False), s('fingerprint', 64, nullable=False),
        s('rule', 40, nullable=False), s('rules_version', 80, nullable=False), s('category', 15, nullable=False),
        s('severity', 8, nullable=False), s('activity_type', 40, nullable=False), s('scope', 1),
        sa.Column('month', sa.Date(), nullable=False), s('unit', 10, nullable=False), number('observed'), number('expected'),
        number('expected_low'), number('expected_high'), sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('record_ids', sa.JSON(), nullable=False), s('data_sha256', 64, nullable=False), s('data_origin', 30, nullable=False),
        s('status', 15, nullable=False), sa.Column('present', sa.Boolean(), nullable=False), s('assigned_to', 255),
        s('acknowledged_by', 255), ts('acknowledged_at'), s('closed_by', 255), ts('closed_at'), sa.Column('close_reason', sa.Text()),
        s('detected_by', 255, nullable=False), ts('detected_at', nullable=False), ts('last_seen_at', nullable=False),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_climate_alert_org_id'),
        sa.UniqueConstraint('organization_id', 'fingerprint', name='uq_esg_climate_alert_fingerprint'),
        facility(ALERT),
        sa.CheckConstraint("status IN ('DETECTED','OPEN','INVESTIGATING','RESOLVED','DISMISSED')", name='ck_esg_climate_alert_status'),
        sa.CheckConstraint("category IN ('data_quality','operational','statistical','reporting')", name='ck_esg_climate_alert_category'),
        sa.CheckConstraint("severity IN ('high','medium','low')", name='ck_esg_climate_alert_severity'),
        sa.CheckConstraint(ORIGINS, name='ck_esg_climate_alert_origin'),
        sa.CheckConstraint("status NOT IN ('RESOLVED','DISMISSED') OR (closed_by IS NOT NULL AND close_reason IS NOT NULL)",
                           name='ck_esg_climate_alert_closed'))
    op.create_index(f'ix_{ALERT}_worklist', ALERT, ['organization_id', 'status', 'severity'])
    for table in (FORECAST, ALERT):
        op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])

    dialect = op.get_bind().dialect.name
    ddl = audit_chain.append_only_ddl(dialect, FORECAST)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl([FORECAST, ALERT])
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    conn = op.get_bind()
    for table in (ALERT, FORECAST):
        n = conn.execute(sa.text(f"SELECT count(*) FROM {table}")).scalar()
        if n:
            raise RuntimeError(f"{n} row(s) in {table} exist; the schema before 0019 cannot hold them")
    op.drop_table(ALERT)
    op.drop_table(FORECAST)
