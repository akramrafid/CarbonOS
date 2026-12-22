"""append-only audit trail with a hash chain, Scope 3 exclusions, voidable ownership entries

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-23

- esg_audit_event: chain_seq, prev_hash, event_hash, hash_version. Existing events are chained in id order with
  hash_version 0: this fixes their content from now on and says nothing about changes made before.
- esg_audit_event and esg_report_snapshot: triggers reject UPDATE, DELETE and TRUNCATE.
- esg_scope3_record: status EXCLUDED, which needs a reviewer and a reason.
- esg_facility_ownership: voided_by, voided_at, void_reason.

No locked report, calculation run or activity is changed. A later SQLite batch migration of a protected table
rebuilds it without its triggers: that migration must create them again (audit_chain.trigger_ddl).
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None

_OLD_STATUS = "status IN ('DRAFT','SUBMITTED','APPROVED','REJECTED','SUPERSEDED')"
_NEW_STATUS = "status IN ('DRAFT','SUBMITTED','APPROVED','REJECTED','SUPERSEDED','EXCLUDED')"
_EXCLUSION = "status <> 'EXCLUDED' OR (reviewed_by IS NOT NULL AND review_comment IS NOT NULL)"
_CHAIN = (('chain_seq', sa.Integer()), ('prev_hash', sa.String(64)), ('event_hash', sa.String(64)),
          ('hash_version', sa.Integer()))


def _chain_existing(conn):
    ev = sa.table('esg_audit_event', *[sa.column(c) for c in (
        'id', 'organization_id', 'actor_sub', 'action', 'entity_type', 'entity_id')],
        sa.column('data', sa.JSON), sa.column('created_at', sa.DateTime(timezone=True)),
        *[sa.column(c) for c, _ in _CHAIN])
    heads = {}
    for r in conn.execute(sa.select(ev).order_by(ev.c.id)).mappings().all():
        seq, prev = heads.get(r['organization_id'], (0, audit_chain.GENESIS))
        row = {**r, 'chain_seq': seq + 1, 'prev_hash': prev, 'hash_version': audit_chain.BACKFILLED}
        row['event_hash'] = audit_chain.event_hash(row)
        conn.execute(ev.update().where(ev.c.id == r['id']).values(**{c: row[c] for c, _ in _CHAIN}))
        heads[r['organization_id']] = (seq + 1, row['event_hash'])


def upgrade():
    conn = op.get_bind()
    with op.batch_alter_table('esg_audit_event') as b:
        for name, type_ in _CHAIN:
            b.add_column(sa.Column(name, type_, nullable=True))
    _chain_existing(conn)
    with op.batch_alter_table('esg_audit_event') as b:
        for name, type_ in _CHAIN:
            b.alter_column(name, existing_type=type_, nullable=False)
        b.create_unique_constraint('uq_esg_audit_chain_seq', ['organization_id', 'chain_seq'])
    with op.batch_alter_table('esg_scope3_record') as b:
        b.drop_constraint('ck_esg_scope3_status', type_='check')
        b.create_check_constraint('ck_esg_scope3_status', _NEW_STATUS)
        b.create_check_constraint('ck_esg_scope3_exclusion_reason', _EXCLUSION)
    with op.batch_alter_table('esg_facility_ownership') as b:
        b.add_column(sa.Column('voided_by', sa.String(255)))
        b.add_column(sa.Column('voided_at', sa.DateTime(timezone=True)))
        b.add_column(sa.Column('void_reason', sa.Text()))
    for sql in audit_chain.trigger_ddl(conn.dialect.name):
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    conn = op.get_bind()
    for sql in audit_chain.drop_trigger_ddl(conn.dialect.name):
        op.execute(sql)
    # A void entry would become active again: refuse rather than change results silently.
    if conn.execute(sa.text("SELECT count(*) FROM esg_facility_ownership WHERE voided_at IS NOT NULL")).scalar():
        raise RuntimeError("Void ownership entries exist; resolve them before downgrading below 0015")
    with op.batch_alter_table('esg_facility_ownership') as b:
        for c in ('void_reason', 'voided_at', 'voided_by'):
            b.drop_column(c)
    op.execute("UPDATE esg_scope3_record SET status = 'REJECTED' WHERE status = 'EXCLUDED'")
    with op.batch_alter_table('esg_scope3_record') as b:
        b.drop_constraint('ck_esg_scope3_exclusion_reason', type_='check')
        b.drop_constraint('ck_esg_scope3_status', type_='check')
        b.create_check_constraint('ck_esg_scope3_status', _OLD_STATUS)
    with op.batch_alter_table('esg_audit_event') as b:
        b.drop_constraint('uq_esg_audit_chain_seq', type_='unique')
        for name, _ in reversed(_CHAIN):
            b.drop_column(name)
