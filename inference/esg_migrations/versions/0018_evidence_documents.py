"""Evidence documents: one record for each source document, with its lifecycle

New table only. No existing value is changed. Every bill that is already stored gets a record in the state NEEDS_REVIEW:
nobody has decided about the document as such, so nothing else would be true. Values, postings and reports keep every byte.

Refuses to downgrade while a document exists that did not come with a bill: the older schema cannot hold it.

Revision ID: 0018
Revises: 0017
"""
import re
import uuid

import sqlalchemy as sa
from alembic import op

from esg_rag import tenancy

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None

TABLE = 'esg_evidence_document'
OPEN = "status NOT IN ('REJECTED','SUPERSEDED','ARCHIVED')"
IN = {
    'status': ("DRAFT", "UPLOADED", "PROCESSING", "EXTRACTED", "NEEDS_REVIEW", "APPROVED", "REJECTED", "SUPERSEDED", "ARCHIVED"),
    'type': ("electricity_bill", "gas_bill", "fuel_record", "refrigerant_record", "renewable_record", "meter_reading",
             "supplier_declaration", "factor_source", "environmental_compliance", "other"),
    'origin': ("upload", "guided_intake", "manual_entry", "demo_dataset"),
    'sensitivity': ("internal", "confidential", "restricted"),
    'language': ("en", "bn", "mixed", "unknown"),
    'scan': ("NOT_SCANNED", "CLEAN"),
    'file': ("NONE", "RETAINED", "NOT_RETAINED", "DELETED"),
}
COLUMN = {'type': 'document_type', 'scan': 'scan_status', 'file': 'file_status'}


def _type_of(document_type):
    text = document_type or ""
    return "gas_bill" if text.startswith("gas") else "electricity_bill" if text.startswith("electricity") else "other"


def upgrade():
    ts = lambda name, **kw: sa.Column(name, sa.DateTime(timezone=True), **kw)
    s = lambda name, n, **kw: sa.Column(name, sa.String(n), **kw)
    op.create_table(
        TABLE,
        s('id', 36, primary_key=True),
        sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False),
        s('facility_id', 36), s('bill_id', 36), s('supersedes_id', 36), sa.Column('version', sa.Integer(), nullable=False),
        s('document_type', 30, nullable=False), s('suggested_type', 30), s('sensitivity', 12, nullable=False),
        s('origin', 15, nullable=False), s('source_note', 500), s('filename', 255), s('media_type', 40),
        sa.Column('size_bytes', sa.Integer()), s('sha256', 64), s('language', 8, nullable=False),
        sa.Column('period_start', sa.Date()), sa.Column('period_end', sa.Date()), s('status', 12, nullable=False),
        s('scan_status', 12, nullable=False), s('file_status', 12, nullable=False), s('extraction_version', 80),
        sa.Column('pages', sa.JSON()), sa.Column('findings', sa.JSON(), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False), ts('queued_at'), ts('lease_until'), sa.Column('read_ms', sa.Integer()),
        s('uploaded_by', 255, nullable=False), ts('created_at', nullable=False), ts('updated_at', nullable=False),
        s('reviewed_by', 255), ts('reviewed_at'), sa.Column('review_comment', sa.Text()),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_evidence_document_org_id'),
        sa.ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'],
                                name='fk_esg_evidence_document_facility'),
        sa.ForeignKeyConstraint(['organization_id', 'bill_id'], ['esg_bill.organization_id', 'esg_bill.id'],
                                name='fk_esg_evidence_document_bill'),
        sa.ForeignKeyConstraint(['organization_id', 'supersedes_id'], [f'{TABLE}.organization_id', f'{TABLE}.id'],
                                name='fk_esg_evidence_document_supersedes'),
        *(sa.CheckConstraint(f"{COLUMN.get(k, k)} IN ('" + "','".join(v) + "')", name=f'ck_esg_evidence_document_{k}')
          for k, v in IN.items()),
        sa.CheckConstraint("status = 'DRAFT' OR status = 'ARCHIVED' OR sha256 IS NOT NULL", name='ck_esg_evidence_document_hash'),
        sa.CheckConstraint("status NOT IN ('APPROVED','REJECTED') OR reviewed_by IS NOT NULL",
                           name='ck_esg_evidence_document_reviewer'),
        sa.CheckConstraint("status <> 'APPROVED' OR reviewed_by <> uploaded_by", name='ck_esg_evidence_document_dual_control'),
        sa.CheckConstraint("version >= 1", name='ck_esg_evidence_document_version'))
    op.create_index(f'ix_{TABLE}_organization_id', TABLE, ['organization_id'])
    op.create_index(f'ix_{TABLE}_queue', TABLE, ['status', 'queued_at'])
    for name, column, where in (('file', 'sha256', f"origin = 'upload' AND {OPEN}"), ('successor', 'supersedes_id', OPEN)):
        op.create_index(f'uq_{TABLE}_{name}', TABLE, ['organization_id', column], unique=True,
                        postgresql_where=sa.text(where), sqlite_where=sa.text(where))

    conn = op.get_bind()
    meta = sa.MetaData()
    table = sa.Table(TABLE, meta, autoload_with=conn)
    bills = conn.execute(sa.text(
        "SELECT b.id, b.organization_id, b.facility_id, b.filename, b.document_sha256, b.source, b.created_by, b.created_at, "
        "p.document_type FROM esg_bill b LEFT JOIN esg_bill_profile p ON p.id = b.profile_id").columns(
        created_at=sa.DateTime(timezone=True))).mappings().all()
    for b in bills:
        named = re.match(r'^([0-9a-f]{64})_(.*)$', b['filename'] or '')
        conn.execute(table.insert().values(
            id=str(uuid.uuid4()), organization_id=b['organization_id'], facility_id=b['facility_id'], bill_id=b['id'], version=1,
            document_type=_type_of(b['document_type']), sensitivity='confidential',
            origin='manual_entry' if b['source'] == 'manual' else 'guided_intake',
            filename=named.group(2) if named else b['filename'], sha256=named.group(1) if named else b['document_sha256'],
            language='unknown', status='NEEDS_REVIEW', scan_status='NOT_SCANNED', file_status='NONE', findings=[], attempts=0,
            uploaded_by=b['created_by'], created_at=b['created_at'], updated_at=b['created_at']))
    if conn.dialect.name == 'postgresql':
        for sql in tenancy.policy_ddl([TABLE]):
            op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    conn = op.get_bind()
    n = conn.execute(sa.text(f"SELECT count(*) FROM {TABLE} WHERE bill_id IS NULL")).scalar()
    if n:
        raise RuntimeError(f"{n} evidence document(s) without a bill exist; the schema before 0018 cannot hold them")
    op.drop_table(TABLE)
