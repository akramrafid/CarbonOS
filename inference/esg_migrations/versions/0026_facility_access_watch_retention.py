"""Access for single facilities, checks by a timer, notices, and how long readings are kept

People: a membership says whether somebody sees every facility or only assigned ones. Everybody who is a member today keeps what they
have; from now on facility managers and operators are limited unless an administrator says otherwise, and a row that says nothing
gives no access. On PostgreSQL a second set of policies (RESTRICTIVE) holds the same border below the service.
Six new tables, two of them append-only. No value, total, hash or reading is changed, and nothing here deletes a reading.
Refuses to downgrade while anybody is limited or invited to single facilities, or a new table has rows: the older schema would open or lose it.

Revision ID: 0026
Revises: 0025
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None

ASSIGNMENT, WATCH, RUN, NOTICE, POLICY, ARCHIVE = TABLES = (
    'esg_facility_assignment', 'esg_meter_watch', 'esg_meter_watch_run', 'esg_notice', 'esg_retention_policy', 'esg_archive')
# Tables of earlier revisions that belong to a facility, directly or through a point, device, bill or piece of equipment.
OLDER = ('esg_facility', 'esg_facility_ownership', 'esg_equipment', 'esg_equipment_event', 'esg_activity_record', 'esg_bill', 'esg_bill_value', 'esg_evidence_document',
         'esg_device', 'esg_meter_point', 'esg_meter_setting', 'esg_device_key', 'esg_calibration', 'esg_reading_batch', 'esg_reading', 'esg_incident')
_OLD = ("role IN ('org_owner','esg_admin','data_contributor','facility_manager','auditor','sustainability_controller',"
        "'external_reviewer','executive_viewer','supplier_collaborator')")
_NEW = _OLD.replace("'supplier_collaborator')", "'supplier_collaborator','facility_operator')")


def upgrade():
    # Members and open invitations of today keep every facility; the default for later rows is "none".
    with op.batch_alter_table('esg_membership') as t:
        t.add_column(sa.Column('facility_access', sa.String(10), nullable=False, server_default='ALL'))
        t.drop_constraint('ck_esg_membership_role', type_='check')
        t.create_check_constraint('ck_esg_membership_role', _NEW)
        t.create_check_constraint('ck_esg_membership_access', "facility_access IN ('ALL','ASSIGNED')")
        t.create_check_constraint('ck_esg_membership_everywhere', "role NOT IN ('org_owner','esg_admin') OR facility_access = 'ALL'")
    with op.batch_alter_table('esg_invitation') as t:
        t.add_column(sa.Column('facility_access', sa.String(10), nullable=False, server_default='ALL'))
    for table in ('esg_membership', 'esg_invitation'):
        with op.batch_alter_table(table) as t:
            t.alter_column('facility_access', server_default='ASSIGNED', existing_type=sa.String(10), existing_nullable=False)

    s = lambda name, n, null=False: sa.Column(name, sa.String(n), nullable=null)
    ts = lambda name, null=False: sa.Column(name, sa.DateTime(timezone=True), nullable=null)
    whole = lambda name, null=False: sa.Column(name, sa.Integer(), nullable=null)
    flag = lambda name: sa.Column(name, sa.Boolean(), nullable=False)
    words = lambda name, null=False: sa.Column(name, sa.Text(), nullable=null)
    key = lambda: (sa.Column('id', sa.String(36), primary_key=True),
                   sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False))
    facility = lambda table: sa.ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'], name=f'fk_{table}_facility')
    unique = lambda table, short, *columns: sa.UniqueConstraint(*columns, name=f'uq_{table}_{short}')
    check = lambda table, short, rule: sa.CheckConstraint(rule, name=f'ck_{table}_{short}')

    op.create_table(
        ASSIGNMENT, *key(), s('user_sub', 255), s('facility_id', 36), s('created_by', 255), ts('created_at'),
        sa.UniqueConstraint('organization_id', 'user_sub', 'facility_id', name='uq_esg_facility_assignment'), facility(ASSIGNMENT),
        sa.ForeignKeyConstraint(['organization_id', 'user_sub'], ['esg_membership.organization_id', 'esg_membership.user_sub'], ondelete='CASCADE', name='fk_esg_facility_assignment_member'))
    op.create_index('ix_esg_facility_assignment_facility', ASSIGNMENT, ['organization_id', 'facility_id'])
    op.create_table(
        WATCH, *key(), s('facility_id', 36), flag('enabled'), whole('every_minutes'), whole('quiet_minutes'), s('notify_from', 6), ts('due_at'), ts('lease_until', True), s('lease_by', 80, True),
        whole('failures'), s('last_error', 60, True), ts('last_run_at', True), ts('last_done_at', True), s('changed_by', 255), ts('changed_at'),
        unique(WATCH, 'facility', 'organization_id', 'facility_id'), facility(WATCH), check(WATCH, 'every', 'every_minutes BETWEEN 5 AND 1440'),
        check(WATCH, 'quiet', 'quiet_minutes BETWEEN 0 AND 10080'), check(WATCH, 'notify', "notify_from IN ('high','medium','low','none')"))
    op.create_index('ix_esg_meter_watch_due', WATCH, ['enabled', 'due_at'])
    op.create_table(
        RUN, *key(), s('facility_id', 36), ts('due_at'), ts('started_at'), ts('finished_at'), s('result', 12), s('worker', 80), whole('found'), whole('continued'), s('error', 60, True),
        facility(RUN), check(RUN, 'result', "result IN ('DONE','FAILED','INTERRUPTED')"))
    done = sa.text("result = 'DONE'")
    op.create_index('uq_esg_meter_watch_run_done', RUN, ['organization_id', 'facility_id', 'due_at'], unique=True, postgresql_where=done, sqlite_where=done)
    op.create_index('ix_esg_meter_watch_run_time', RUN, ['organization_id', 'facility_id', 'finished_at'])
    op.create_table(
        NOTICE, *key(), s('facility_id', 36), sa.Column('incident_id', sa.String(36), sa.ForeignKey('esg_incident.id', ondelete='CASCADE'), nullable=False), s('subject_id', 36), s('rule', 40),
        s('severity', 6), s('kind', 10), s('sink', 20), s('state', 10), whole('attempts'), s('error', 60, True), ts('created_at'), ts('next_at'), ts('delivered_at', True),
        unique(NOTICE, 'once', 'organization_id', 'incident_id', 'kind'), facility(NOTICE), check(NOTICE, 'kind', "kind IN ('OPENED','OVERDUE')"),
        check(NOTICE, 'state', "state IN ('WAITING','DELIVERED','HELD_BACK','FAILED')"), check(NOTICE, 'sink', "sink IN ('TEST_SINK')"))
    op.create_index('ix_esg_notice_waiting', NOTICE, ['organization_id', 'facility_id', 'state'])
    op.create_index('ix_esg_notice_incident_id', NOTICE, ['incident_id'])
    op.create_table(
        POLICY, *key(), whole('version'), whole('archive_after_days', True), whole('keep_days', True), flag('hold'), s('state', 10), words('reason'), s('created_by', 255), ts('created_at'),
        s('decided_by', 255, True), ts('decided_at', True), words('decision', True), unique(POLICY, 'version', 'organization_id', 'version'),
        check(POLICY, 'state', "state IN ('PROPOSED','APPROVED','REJECTED')"), check(POLICY, 'archive', 'archive_after_days IS NULL OR archive_after_days >= 7'),
        check(POLICY, 'keep', 'keep_days IS NULL OR (keep_days >= 1825 AND archive_after_days IS NOT NULL AND keep_days > archive_after_days)'),
        check(POLICY, 'decided', "(state = 'PROPOSED') = (decided_by IS NULL)"), check(POLICY, 'two_people', 'decided_by IS NULL OR decided_by <> created_by'))
    op.create_table(
        ARCHIVE, *key(), s('facility_id', 36), sa.Column('policy_id', sa.String(36), sa.ForeignKey('esg_retention_policy.id', ondelete='CASCADE'), nullable=False), ts('since'), ts('until'),
        whole('readings'), s('content_sha256', 64), s('file_sha256', 64), whole('bytes'), s('created_by', 255), ts('created_at'),
        facility(ARCHIVE), check(ARCHIVE, 'time', 'until > since'), unique(ARCHIVE, 'until', 'organization_id', 'facility_id', 'until'))
    op.create_index('ix_esg_archive_policy_id', ARCHIVE, ['policy_id'])

    dialect, ddl = op.get_bind().dialect.name, []
    for table in TABLES:
        op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])
    for table in (RUN, ARCHIVE):
        ddl += audit_chain.append_only_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl(list(TABLES)) + tenancy.facility_policy_ddl(OLDER + TABLES)
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    bind = op.get_bind()
    limited = bind.execute(sa.text("SELECT count(*) FROM esg_membership WHERE facility_access <> 'ALL' OR role = 'facility_operator'")).scalar()
    if limited:
        raise RuntimeError(f'{limited} member(s) are limited to facilities; the schema before 0026 would show them everything')
    invited = bind.execute(sa.text("SELECT count(*) FROM esg_invitation WHERE accepted_at IS NULL AND revoked_at IS NULL AND (facility_access <> 'ALL' OR role = 'facility_operator')")).scalar()
    if invited:
        raise RuntimeError(f'{invited} open invitation(s) are limited to facilities; the schema before 0026 would show these people everything')
    for table in TABLES:
        rows = bind.execute(sa.text(f'SELECT count(*) FROM {table}')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} exist; the schema before 0026 cannot hold them')
    if bind.dialect.name == 'postgresql':
        for table in OLDER + TABLES:
            op.execute(f'DROP POLICY IF EXISTS facility ON {table}')
    for table in (ARCHIVE, POLICY, NOTICE, RUN, WATCH, ASSIGNMENT):
        op.drop_table(table)
    with op.batch_alter_table('esg_invitation') as t:
        t.drop_column('facility_access')
    with op.batch_alter_table('esg_membership') as t:
        t.drop_constraint('ck_esg_membership_everywhere', type_='check')
        t.drop_constraint('ck_esg_membership_access', type_='check')
        t.drop_constraint('ck_esg_membership_role', type_='check')
        t.create_check_constraint('ck_esg_membership_role', _OLD)
        t.drop_column('facility_access')
