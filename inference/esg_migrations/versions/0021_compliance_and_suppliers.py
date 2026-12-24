"""Compliance records and the supplier network

Eight new tables. Six are append-only; the relationship between two organizations and a document grant change only by being
accepted, ended or taken back. No existing table, value or total is changed.

Row-level security: every row belongs to one organization. The other side of a relationship reads the rows named in
tenancy.py, and only while that relationship is active. There is no foreign key from one organization to another.

Refuses to downgrade while any row exists: the older schema cannot hold it.

Revision ID: 0021
Revises: 0020
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy

revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None

TABLES = ('esg_compliance_record', 'esg_compliance_review', 'esg_supplier_link', 'esg_supplier_request', 'esg_supplier_submission',
          'esg_supplier_decision', 'esg_supplier_share', 'esg_supplier_proposal')
RECORD, REVIEW, LINK, REQUEST, SUBMISSION, DECISION, SHARE, PROPOSAL = TABLES
APPEND_ONLY = tuple(t for t in TABLES if t not in (LINK, SHARE))
ORIGINS = "('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')"


def upgrade():
    s = lambda name, n, *args, **kw: sa.Column(name, sa.String(n), *args, **{'nullable': False, **kw})
    n = lambda name, kind: sa.Column(name, kind, nullable=True)
    x = lambda name, kind, **kw: sa.Column(name, kind, nullable=False, **kw)
    ts = lambda name: x(name, sa.DateTime(timezone=True))
    key = lambda: (s('id', 36, primary_key=True), sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False))
    own = lambda table, column, target, short: sa.ForeignKeyConstraint(['organization_id', column], [f'{target}.organization_id', f'{target}.id'], name=f'fk_{table}_{short}')
    unique = lambda table, short, *columns: sa.UniqueConstraint('organization_id', *columns, name=f'uq_{table}_{short}')
    check = lambda table, short, rule: sa.CheckConstraint(rule, name=f'ck_{table}_{short}')

    op.create_table(
        RECORD, *key(), s('kind', 16), s('record_key', 120), x('version', sa.Integer()), s('title', 200), n('period_id', sa.String(36)), s('data_origin', 30),
        x('content', sa.JSON()), s('content_sha256', 64), s('created_by', 255), ts('created_at'),
        unique(RECORD, 'org_id', 'id'), unique(RECORD, 'version', 'kind', 'record_key', 'version'), own(RECORD, 'period_id', 'esg_reporting_period', 'period'),
        check(RECORD, 'kind', "kind IN ('PROFILE','ANSWER','SOURCE','CBAM','FOOTPRINT','PACKAGE','SUPPLIER_DRAFT')"),
        check(RECORD, 'origin', f'data_origin IN {ORIGINS}'), check(RECORD, 'version', 'version >= 1'))
    op.create_table(
        REVIEW, *key(), s('record_id', 36), s('decision', 20), x('comment', sa.Text()), s('prepared_by', 255), s('reviewed_by', 255), ts('reviewed_at'),
        unique(REVIEW, 'decision', 'record_id', 'decision'), own(REVIEW, 'record_id', RECORD, 'record'),
        check(REVIEW, 'decision', "decision IN ('REVIEWED','RETURNED','METHODOLOGY_REVIEWED','APPROVED','ACTIVE','SUPERSEDED','WITHDRAWN')"),
        check(REVIEW, 'two_people', 'reviewed_by <> prepared_by'))
    op.create_table(
        LINK, *key(), n('supplier_organization_id', sa.String(36)), s('buyer_name', 200),
        s('supplier_name', 200), s('supplier_email', 320), s('status', 10), s('verification', 20), n('verification_note', sa.Text()), n('verified_by', sa.String(255)),
        s('token_sha256', 64), ts('expires_at'), n('consent_version', sa.String(20)), s('invited_by', 255), ts('invited_at'), n('accepted_by', sa.String(255)),
        n('accepted_at', sa.DateTime(timezone=True)), n('ended_by', sa.String(255)), n('ended_at', sa.DateTime(timezone=True)), n('ended_reason', sa.Text()),
        unique(LINK, 'org_id', 'id'), sa.UniqueConstraint('token_sha256', name=f'uq_{LINK}_token'),
        check(LINK, 'status', "status IN ('INVITED','ACTIVE','DECLINED','REVOKED')"),
        check(LINK, 'verification', "verification IN ('NOT_CHECKED','IDENTITY_CHECKED','EVIDENCE_CHECKED')"),
        check(LINK, 'accepted', "status <> 'ACTIVE' OR (supplier_organization_id IS NOT NULL AND accepted_by IS NOT NULL)"),
        check(LINK, 'two', 'supplier_organization_id IS NULL OR supplier_organization_id <> organization_id'))
    active = sa.text("status = 'ACTIVE'")
    op.create_index(f'uq_{LINK}_pair', LINK, ['organization_id', 'supplier_organization_id'], unique=True, postgresql_where=active, sqlite_where=active)
    op.create_index(f'ix_{LINK}_supplier_organization_id', LINK, ['supplier_organization_id'])
    op.create_table(
        REQUEST, *key(), s('link_id', 36), s('period_id', 36), s('title', 200), n('due_date', sa.Date()), x('content', sa.JSON()), s('data_origin', 30),
        s('created_by', 255), ts('created_at'),
        unique(REQUEST, 'org_id', 'id'), own(REQUEST, 'link_id', LINK, 'link'), own(REQUEST, 'period_id', 'esg_reporting_period', 'period'))
    op.create_index(f'ix_{REQUEST}_link_id', REQUEST, ['link_id'])
    op.create_table(
        SUBMISSION, *key(), s('buyer_organization_id', 36), s('link_id', 36), s('request_id', 36),
        x('version', sa.Integer()), s('idempotency_key', 64), x('confidential', sa.Boolean()), x('content', sa.JSON()), s('content_sha256', 64),
        s('data_origin', 30), s('created_by', 255), ts('created_at'),
        unique(SUBMISSION, 'org_id', 'id'), unique(SUBMISSION, 'version', 'request_id', 'version'), unique(SUBMISSION, 'key', 'request_id', 'idempotency_key'),
        check(SUBMISSION, 'version', 'version >= 1'))
    op.create_index(f'ix_{SUBMISSION}_buyer_organization_id', SUBMISSION, ['buyer_organization_id'])
    op.create_index(f'ix_{SUBMISSION}_request_id', SUBMISSION, ['request_id'])
    op.create_table(
        DECISION, *key(), s('link_id', 36), s('request_id', 36), s('submission_id', 36), x('submission_version', sa.Integer()), s('submission_sha256', 64),
        s('decision', 16), x('comment', sa.Text()), x('findings', sa.JSON()), n('accepted', sa.JSON()), x('confidential', sa.Boolean()), s('requested_by', 255),
        s('decided_by', 255), ts('decided_at'),
        unique(DECISION, 'org_id', 'id'), unique(DECISION, 'submission', 'submission_id'), own(DECISION, 'request_id', REQUEST, 'request'),
        check(DECISION, 'decision', "decision IN ('ACCEPTED','MORE_EVIDENCE','INCOMPLETE','REJECTED')"), check(DECISION, 'two_people', 'decided_by <> requested_by'))
    op.create_index(f'ix_{DECISION}_request_id', DECISION, ['request_id'])
    op.create_table(
        SHARE, *key(), s('buyer_organization_id', 36), s('link_id', 36), s('document_id', 36), s('filename', 255), s('document_type', 30),
        n('media_type', sa.String(40)), n('size_bytes', sa.Integer()), s('sha256', 64), s('scan_status', 12), n('period_start', sa.Date()), n('period_end', sa.Date()),
        x('confidential', sa.Boolean()), s('granted_by', 255), ts('granted_at'), n('revoked_by', sa.String(255)), n('revoked_at', sa.DateTime(timezone=True)),
        unique(SHARE, 'org_id', 'id'), own(SHARE, 'document_id', 'esg_evidence_document', 'document'))
    still = sa.text('revoked_at IS NULL')
    op.create_index(f'uq_{SHARE}_open', SHARE, ['organization_id', 'link_id', 'document_id'], unique=True, postgresql_where=still, sqlite_where=still)
    op.create_index(f'ix_{SHARE}_buyer_organization_id', SHARE, ['buyer_organization_id'])
    op.create_table(
        PROPOSAL, *key(), s('decision_id', 36), x('line_no', sa.Integer()), s('scope3_record_id', 36, sa.ForeignKey('esg_scope3_record.id')), s('created_by', 255), ts('created_at'),
        unique(PROPOSAL, 'line', 'decision_id', 'line_no'), own(PROPOSAL, 'decision_id', DECISION, 'decision'))

    dialect, ddl = op.get_bind().dialect.name, []
    for table in TABLES:
        op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])
        if table in APPEND_ONLY:
            ddl += audit_chain.append_only_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl(list(TABLES))
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    for table in TABLES:
        rows = op.get_bind().execute(sa.text(f'SELECT count(*) FROM {table}')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} exist; the schema before 0021 cannot hold them')
    for table in reversed(TABLES):
        op.drop_table(table)
