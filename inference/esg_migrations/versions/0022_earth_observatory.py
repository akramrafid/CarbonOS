"""Records and reviews of the Earth Observatory

Two new append-only tables with row-level security. No existing table, value or total is changed, and the ledger reads neither.
Refuses to downgrade while any row exists: the older schema cannot hold it.

Revision ID: 0022
Revises: 0021
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy

revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None

RECORD, REVIEW = TABLES = ('esg_geo_record', 'esg_geo_review')


def upgrade():
    s = lambda name, n, **kw: sa.Column(name, sa.String(n), **{'nullable': False, **kw})
    ts = lambda name: sa.Column(name, sa.DateTime(timezone=True), nullable=False)
    key = lambda: (s('id', 36, primary_key=True), sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False))
    own = lambda column, target, short: sa.ForeignKeyConstraint(['organization_id', column], [f'{target}.organization_id', f'{target}.id'], name=f'fk_{REVIEW}_{short}')
    unique = lambda table, short, *columns: sa.UniqueConstraint('organization_id', *columns, name=f'uq_{table}_{short}')
    check = lambda table, short, rule: sa.CheckConstraint(rule, name=f'ck_{table}_{short}')

    op.create_table(
        RECORD, *key(), s('kind', 8), s('site_id', 36), s('record_key', 120), sa.Column('version', sa.Integer(), nullable=False), s('title', 200), s('data_class', 20), s('data_origin', 30),
        sa.Column('observed_on', sa.Date()), sa.Column('content', sa.JSON(), nullable=False), s('content_sha256', 64), s('file_sha256', 64, nullable=True), s('client_key', 64, nullable=True),
        s('created_by', 255), ts('created_at'),
        unique(RECORD, 'org_id', 'id'), unique(RECORD, 'version', 'kind', 'record_key', 'version'), unique(RECORD, 'client_key', 'client_key'),
        check(RECORD, 'kind', "kind IN ('SITE','SCENE','RESULT','FIELD','REPORT')"),
        check(RECORD, 'class', "data_class IN ('STATEMENT','PUBLIC_OBSERVATION','PUBLISHED_MAP','DERIVED','FIELD_RECORD')"),
        check(RECORD, 'origin', "data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')"), check(RECORD, 'version', 'version >= 1'),
        check(RECORD, 'file', "kind <> 'SCENE' OR file_sha256 IS NOT NULL"))
    op.create_index(f'ix_{RECORD}_site', RECORD, ['organization_id', 'site_id', 'kind'])
    op.create_table(
        REVIEW, *key(), s('record_id', 36), s('decision', 20), sa.Column('comment', sa.Text(), nullable=False), s('verifier', 200, nullable=True), s('evidence_id', 36, nullable=True),
        s('prepared_by', 255), s('reviewed_by', 255), ts('reviewed_at'),
        unique(REVIEW, 'decision', 'record_id', 'decision'), own('record_id', RECORD, 'record'), own('evidence_id', 'esg_evidence_document', 'evidence'),
        check(REVIEW, 'decision', "decision IN ('REVIEW_REQUESTED','REVIEWED','ACCEPTED_INTERNALLY','EXTERNALLY_VERIFIED','REJECTED')"),
        check(REVIEW, 'two_people', "decision = 'REVIEW_REQUESTED' OR reviewed_by <> prepared_by"),
        check(REVIEW, 'proof', "decision <> 'EXTERNALLY_VERIFIED' OR (evidence_id IS NOT NULL AND verifier IS NOT NULL)"))

    dialect, ddl = op.get_bind().dialect.name, []
    for table in TABLES:
        op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])
        ddl += audit_chain.append_only_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl(list(TABLES))
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    for table in TABLES:
        rows = op.get_bind().execute(sa.text(f'SELECT count(*) FROM {table}')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} exist; the schema before 0022 cannot hold them')
    for table in reversed(TABLES):
        op.drop_table(table)
