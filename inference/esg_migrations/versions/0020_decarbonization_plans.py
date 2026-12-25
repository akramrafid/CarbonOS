"""Decarbonization plans: versions of scenarios and their review

Two new append-only tables. No existing table, value or total is changed, and no ledger table refers to them.

Refuses to downgrade while a plan exists: the older schema cannot hold it.

Revision ID: 0020
Revises: 0019
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy

revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None

SCENARIO, REVIEW = 'esg_decarb_scenario', 'esg_decarb_review'


def upgrade():
    ts = lambda name: sa.Column(name, sa.DateTime(timezone=True), nullable=False)
    s = lambda name, n, **kw: sa.Column(name, sa.String(n), **{'nullable': False, **kw})
    org = lambda: sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False)
    op.create_table(
        SCENARIO,
        s('id', 36, primary_key=True), org(), s('plan_key', 36), sa.Column('version', sa.Integer(), nullable=False), s('name', 120),
        sa.Column('note', sa.Text()), s('period_id', 36), s('data_class', 20), s('data_origin', 30), s('scenario_sha256', 64),
        s('result_sha256', 64), sa.Column('content', sa.JSON(), nullable=False), s('content_sha256', 64), s('created_by', 255), ts('created_at'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_decarb_scenario_org_id'),
        sa.UniqueConstraint('organization_id', 'plan_key', 'version', name='uq_esg_decarb_scenario_version'),
        sa.ForeignKeyConstraint(['organization_id', 'period_id'], ['esg_reporting_period.organization_id', 'esg_reporting_period.id'],
                                name='fk_esg_decarb_scenario_period'),
        sa.CheckConstraint("data_class = 'PLANNING_ONLY'", name='ck_esg_decarb_scenario_class'),
        sa.CheckConstraint('version >= 1', name='ck_esg_decarb_scenario_version'),
        sa.CheckConstraint("data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')", name='ck_esg_decarb_scenario_origin'))
    op.create_index(f'ix_{SCENARIO}_created', SCENARIO, ['organization_id', 'created_at'])
    op.create_table(
        REVIEW,
        s('id', 36, primary_key=True), org(), s('scenario_id', 36), s('decision', 20), sa.Column('comment', sa.Text(), nullable=False),
        s('prepared_by', 255), s('reviewed_by', 255), ts('reviewed_at'),
        sa.UniqueConstraint('organization_id', 'scenario_id', name='uq_esg_decarb_review_scenario'),
        sa.ForeignKeyConstraint(['organization_id', 'scenario_id'], [f'{SCENARIO}.organization_id', f'{SCENARIO}.id'],
                                name='fk_esg_decarb_review_scenario'),
        sa.CheckConstraint("decision IN ('ASSUMPTIONS_CHECKED','RETURNED')", name='ck_esg_decarb_review_decision'),
        sa.CheckConstraint('reviewed_by <> prepared_by', name='ck_esg_decarb_review_two_people'))
    dialect = op.get_bind().dialect.name
    ddl = []
    for table in (SCENARIO, REVIEW):
        op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])
        ddl += audit_chain.append_only_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl([SCENARIO, REVIEW])
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    n = op.get_bind().execute(sa.text(f'SELECT count(*) FROM {SCENARIO}')).scalar()
    if n:
        raise RuntimeError(f'{n} row(s) in {SCENARIO} exist; the schema before 0020 cannot hold them')
    op.drop_table(REVIEW)
    op.drop_table(SCENARIO)
