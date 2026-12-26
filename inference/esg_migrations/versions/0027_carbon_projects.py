"""Carbon projects, units recorded from a registry, and reviewers from outside

Seven new tables. Six are append-only, and five check every new row inside the database: the origin follows the organization, the same
serial number or the same unit is not used twice, nobody decides about an own entry, and an opinion comes from another organization.
Nothing here is a registry: there is no status "issued" and no function that makes a serial number.
No older table, value or hash is changed. Refuses to downgrade while a new table has rows, because the older schema would lose them.

Revision ID: 0027
Revises: 0026
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, carbon_tables, tenancy

revision = '0027'
down_revision = '0026'
branch_labels = None
depends_on = None

TABLES = ('esg_carbon_project', 'esg_carbon_record', 'esg_carbon_event', 'esg_carbon_lot', 'esg_carbon_entry', 'esg_carbon_grant', 'esg_carbon_opinion')


def upgrade():
    op.create_table('esg_carbon_project',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('facility_id', sa.String(length=36), nullable=True),
        sa.Column('category', sa.String(length=20), nullable=False),
        sa.Column('data_origin', sa.String(length=30), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=True),
        sa.Column('created_by', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("category IN ('AFFORESTATION','MANGROVE','AGRICULTURE','BIOCHAR','RENEWABLE_ENERGY','ENERGY_EFFICIENCY','METHANE','OTHER')", name='ck_esg_carbon_project_category'),
        sa.CheckConstraint("data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')", name='ck_esg_carbon_project_origin'),
        sa.ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'], name='fk_esg_carbon_project_facility'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'client_key', name='uq_esg_carbon_project_client_key'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_project_org_id')
    )
    op.create_index('ix_esg_carbon_project_facility', 'esg_carbon_project', ['organization_id', 'facility_id'], unique=False)
    op.create_index(op.f('ix_esg_carbon_project_organization_id'), 'esg_carbon_project', ['organization_id'], unique=False)
    op.create_table('esg_carbon_record',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('kind', sa.String(length=14), nullable=False),
        sa.Column('record_key', sa.String(length=120), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('data_origin', sa.String(length=30), nullable=False),
        sa.Column('content', sa.JSON(), nullable=False),
        sa.Column('content_sha256', sa.String(length=64), nullable=False),
        sa.Column('client_key', sa.String(length=64), nullable=True),
        sa.Column('created_by', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')", name='ck_esg_carbon_record_origin'),
        sa.CheckConstraint("kind IN ('PROJECT','PERIOD','METHOD','BASELINE','ADDITIONALITY','RISK','EVIDENCE','REPORT','ACTION','ANSWER','STATEMENT','REFERENCE','SCENARIO','PRICE','DOSSIER')", name='ck_esg_carbon_record_kind'),
        sa.CheckConstraint("project_id IS NOT NULL OR kind = 'PRICE'", name='ck_esg_carbon_record_project'),
        sa.CheckConstraint('version >= 1', name='ck_esg_carbon_record_version'),
        sa.ForeignKeyConstraint(['organization_id', 'project_id'], ['esg_carbon_project.organization_id', 'esg_carbon_project.id'], name='fk_esg_carbon_record_project'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'client_key', name='uq_esg_carbon_record_client_key'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_record_org_id'),
        sa.UniqueConstraint('organization_id', 'kind', 'record_key', 'version', name='uq_esg_carbon_record_version')
    )
    op.create_index(op.f('ix_esg_carbon_record_organization_id'), 'esg_carbon_record', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_record_project', 'esg_carbon_record', ['organization_id', 'project_id', 'kind'], unique=False)
    op.create_table('esg_carbon_event',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=True),
        sa.Column('seq', sa.Integer(), nullable=True),
        sa.Column('subject', sa.String(length=8), nullable=False),
        sa.Column('subject_id', sa.String(length=36), nullable=False),
        sa.Column('code', sa.String(length=26), nullable=False),
        sa.Column('content', sa.JSON(), nullable=False),
        sa.Column('evidence_id', sa.String(length=36), nullable=True),
        sa.Column('actor', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("code IN ('TO_DRAFT','TO_IN_PREPARATION','TO_UNDER_INTERNAL_REVIEW','TO_INTERNALLY_REVIEWED','TO_WITH_OUTSIDE_REVIEWER','TO_MONITORING','TO_SUSPENDED','TO_WITHDRAWN','TO_CLOSED','ACCEPTED','RETURNED','VOID_PROPOSED','VOIDED','ASSIGNED','INTEREST_DECLARED','COMMENT')", name='ck_esg_carbon_event_code'),
        sa.CheckConstraint("subject IN ('PROJECT','RECORD','LOT','ENTRY')", name='ck_esg_carbon_event_subject'),
        sa.ForeignKeyConstraint(['organization_id', 'evidence_id'], ['esg_evidence_document.organization_id', 'esg_evidence_document.id'], name='fk_esg_carbon_event_evidence'),
        sa.ForeignKeyConstraint(['organization_id', 'project_id'], ['esg_carbon_project.organization_id', 'esg_carbon_project.id'], name='fk_esg_carbon_event_project'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_event_org_id'),
        sa.UniqueConstraint('organization_id', 'project_id', 'seq', name='uq_esg_carbon_event_seq')
    )
    op.create_index('ix_esg_carbon_event_evidence', 'esg_carbon_event', ['organization_id', 'evidence_id'], unique=False)
    op.create_index(op.f('ix_esg_carbon_event_organization_id'), 'esg_carbon_event', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_event_subject', 'esg_carbon_event', ['organization_id', 'subject_id'], unique=False)
    op.create_index('uq_esg_carbon_event_decision', 'esg_carbon_event', ['organization_id', 'subject_id'], unique=True, postgresql_where=sa.text("code IN ('ACCEPTED','RETURNED')"), sqlite_where=sa.text("code IN ('ACCEPTED','RETURNED')"))
    op.create_index('uq_esg_carbon_event_void', 'esg_carbon_event', ['organization_id', 'subject_id', 'code'], unique=True, postgresql_where=sa.text("code IN ('VOID_PROPOSED','VOIDED')"), sqlite_where=sa.text("code IN ('VOID_PROPOSED','VOIDED')"))
    op.create_table('esg_carbon_lot',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=False),
        sa.Column('data_origin', sa.String(length=30), nullable=False),
        sa.Column('programme', sa.String(length=80), nullable=False),
        sa.Column('registry_reference', sa.String(length=120), nullable=False),
        sa.Column('issuance_reference', sa.String(length=120), nullable=False),
        sa.Column('prefix', sa.String(length=80), nullable=False),
        sa.Column('suffix', sa.String(length=120), nullable=False),
        sa.Column('series', sa.String(length=300), nullable=False),
        sa.Column('first_no', sa.BigInteger(), nullable=False),
        sa.Column('last_no', sa.BigInteger(), nullable=False),
        sa.Column('quantity', sa.BigInteger(), nullable=False),
        sa.Column('unit', sa.String(length=10), nullable=False),
        sa.Column('vintage_start', sa.Date(), nullable=False),
        sa.Column('vintage_end', sa.Date(), nullable=False),
        sa.Column('holder', sa.String(length=200), nullable=False),
        sa.Column('evidence_id', sa.String(length=36), nullable=True),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('created_by', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("(data_origin = 'FICTIONAL_DEMONSTRATION') = (substr(prefix, 1, 4) = 'SIM-')", name='ck_esg_carbon_lot_marked'),
        sa.CheckConstraint("data_origin = 'FICTIONAL_DEMONSTRATION' OR evidence_id IS NOT NULL", name='ck_esg_carbon_lot_proof'),
        sa.CheckConstraint("data_origin IN ('APPROVED_RECORDS','FICTIONAL_DEMONSTRATION')", name='ck_esg_carbon_lot_origin'),
        sa.CheckConstraint("unit = 'tCO2e'", name='ck_esg_carbon_lot_unit'),
        sa.CheckConstraint('first_no >= 0 AND last_no >= first_no AND last_no < 1000000000000000 AND quantity = last_no - first_no + 1', name='ck_esg_carbon_lot_range'),
        sa.CheckConstraint('vintage_end >= vintage_start', name='ck_esg_carbon_lot_vintage'),
        sa.ForeignKeyConstraint(['organization_id', 'evidence_id'], ['esg_evidence_document.organization_id', 'esg_evidence_document.id'], name='fk_esg_carbon_lot_evidence'),
        sa.ForeignKeyConstraint(['organization_id', 'project_id'], ['esg_carbon_project.organization_id', 'esg_carbon_project.id'], name='fk_esg_carbon_lot_project'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'client_key', name='uq_esg_carbon_lot_client_key'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_lot_org_id')
    )
    op.create_index('ix_esg_carbon_lot_evidence', 'esg_carbon_lot', ['organization_id', 'evidence_id'], unique=False)
    op.create_index(op.f('ix_esg_carbon_lot_organization_id'), 'esg_carbon_lot', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_lot_project', 'esg_carbon_lot', ['organization_id', 'project_id'], unique=False)
    op.create_index('ix_esg_carbon_lot_series', 'esg_carbon_lot', ['organization_id', 'series'], unique=False)
    op.create_table('esg_carbon_entry',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=False),
        sa.Column('lot_id', sa.String(length=36), nullable=False),
        sa.Column('kind', sa.String(length=12), nullable=False),
        sa.Column('first_no', sa.BigInteger(), nullable=False),
        sa.Column('last_no', sa.BigInteger(), nullable=False),
        sa.Column('effective_on', sa.Date(), nullable=False),
        sa.Column('counterpart', sa.String(length=200), nullable=True),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('registry_reference', sa.String(length=120), nullable=False),
        sa.Column('evidence_id', sa.String(length=36), nullable=True),
        sa.Column('client_key', sa.String(length=64), nullable=False),
        sa.Column('created_by', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind <> 'TRANSFERRED' OR counterpart IS NOT NULL", name='ck_esg_carbon_entry_counterpart'),
        sa.CheckConstraint("kind IN ('RETIRED','CANCELLED','TRANSFERRED','REVERSED')", name='ck_esg_carbon_entry_kind'),
        sa.CheckConstraint('first_no >= 0 AND last_no >= first_no', name='ck_esg_carbon_entry_range'),
        sa.ForeignKeyConstraint(['organization_id', 'evidence_id'], ['esg_evidence_document.organization_id', 'esg_evidence_document.id'], name='fk_esg_carbon_entry_evidence'),
        sa.ForeignKeyConstraint(['organization_id', 'lot_id'], ['esg_carbon_lot.organization_id', 'esg_carbon_lot.id'], name='fk_esg_carbon_entry_lot'),
        sa.ForeignKeyConstraint(['organization_id', 'project_id'], ['esg_carbon_project.organization_id', 'esg_carbon_project.id'], name='fk_esg_carbon_entry_project'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'client_key', name='uq_esg_carbon_entry_client_key'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_entry_org_id')
    )
    op.create_index('ix_esg_carbon_entry_evidence', 'esg_carbon_entry', ['organization_id', 'evidence_id'], unique=False)
    op.create_index('ix_esg_carbon_entry_lot', 'esg_carbon_entry', ['organization_id', 'lot_id'], unique=False)
    op.create_index(op.f('ix_esg_carbon_entry_organization_id'), 'esg_carbon_entry', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_entry_project', 'esg_carbon_entry', ['organization_id', 'project_id'], unique=False)
    op.create_table('esg_carbon_grant',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=False),
        sa.Column('dossier_id', sa.String(length=36), nullable=False),
        sa.Column('dossier_sha256', sa.String(length=64), nullable=False),
        sa.Column('owner_name', sa.String(length=200), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('reviewer_name', sa.String(length=200), nullable=False),
        sa.Column('reviewer_email', sa.String(length=320), nullable=False),
        sa.Column('reviewer_organization_id', sa.String(length=36), nullable=True),
        sa.Column('data_origin', sa.String(length=30), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False),
        sa.Column('token_sha256', sa.String(length=64), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('invited_by', sa.String(length=255), nullable=False),
        sa.Column('invited_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('accepted_by', sa.String(length=255), nullable=True),
        sa.Column('accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('ended_by', sa.String(length=255), nullable=True),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status <> 'ACTIVE' OR (reviewer_organization_id IS NOT NULL AND accepted_by IS NOT NULL)", name='ck_esg_carbon_grant_accepted'),
        sa.CheckConstraint("status IN ('INVITED','ACTIVE','DECLINED','ENDED')", name='ck_esg_carbon_grant_status'),
        sa.CheckConstraint('reviewer_organization_id IS NULL OR reviewer_organization_id <> organization_id', name='ck_esg_carbon_grant_outside'),
        sa.ForeignKeyConstraint(['organization_id', 'dossier_id'], ['esg_carbon_record.organization_id', 'esg_carbon_record.id'], name='fk_esg_carbon_grant_dossier'),
        sa.ForeignKeyConstraint(['organization_id', 'project_id'], ['esg_carbon_project.organization_id', 'esg_carbon_project.id'], name='fk_esg_carbon_grant_project'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_grant_org_id'),
        sa.UniqueConstraint('token_sha256', name='uq_esg_carbon_grant_token')
    )
    op.create_index('ix_esg_carbon_grant_dossier', 'esg_carbon_grant', ['organization_id', 'dossier_id'], unique=False)
    op.create_index(op.f('ix_esg_carbon_grant_organization_id'), 'esg_carbon_grant', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_grant_project', 'esg_carbon_grant', ['organization_id', 'project_id'], unique=False)
    op.create_index('ix_esg_carbon_grant_reviewer', 'esg_carbon_grant', ['reviewer_organization_id'], unique=False)
    op.create_table('esg_carbon_opinion',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('owner_organization_id', sa.String(length=36), nullable=False),
        sa.Column('project_id', sa.String(length=36), nullable=False),
        sa.Column('grant_id', sa.String(length=36), nullable=False),
        sa.Column('dossier_id', sa.String(length=36), nullable=False),
        sa.Column('dossier_sha256', sa.String(length=64), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('conclusion', sa.String(length=20), nullable=False),
        sa.Column('content', sa.JSON(), nullable=False),
        sa.Column('content_sha256', sa.String(length=64), nullable=False),
        sa.Column('reviewer_name', sa.String(length=200), nullable=False),
        sa.Column('created_by', sa.String(length=255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("conclusion IN ('FINDINGS_OPEN','COMMENTS_ONLY','NO_FURTHER_COMMENTS')", name='ck_esg_carbon_opinion_conclusion'),
        sa.CheckConstraint('organization_id <> owner_organization_id', name='ck_esg_carbon_opinion_outside'),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('organization_id', 'grant_id', 'version', name='uq_esg_carbon_opinion_version'),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_carbon_opinion_org_id')
    )
    op.create_index(op.f('ix_esg_carbon_opinion_organization_id'), 'esg_carbon_opinion', ['organization_id'], unique=False)
    op.create_index('ix_esg_carbon_opinion_owner', 'esg_carbon_opinion', ['owner_organization_id', 'grant_id'], unique=False)

    dialect, ddl = op.get_bind().dialect.name, []
    for table in TABLES:
        if table != 'esg_carbon_grant':  # an invitation is answered and ended
            ddl += audit_chain.append_only_ddl(dialect, table)
        ddl += carbon_tables.rule_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl(list(TABLES)) + tenancy.facility_policy_ddl(TABLES)
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    bind = op.get_bind()
    for table in TABLES:
        rows = bind.execute(sa.text(f'SELECT count(*) FROM {table}')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} exist; the schema before 0027 cannot hold them')
    if bind.dialect.name == 'postgresql':  # one policy reads another table
        for table, name, *_ in tenancy.policies():
            if table in TABLES:
                op.execute(f'DROP POLICY IF EXISTS {name} ON {table}')
        for table in TABLES:
            op.execute(f'DROP POLICY IF EXISTS facility ON {table}')
    for table in reversed(TABLES):
        op.drop_table(table)
        if bind.dialect.name == 'postgresql':
            op.execute(f'DROP FUNCTION IF EXISTS {table}_rules()')
