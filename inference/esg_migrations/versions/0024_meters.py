"""Meters: points, devices, keys, calibrations, readings and incidents

Nine new tables with row-level security, six of them append-only, and one empty column in the ledger. A trigger refuses a ledger
record that comes from a point which is not PHYSICAL. No existing value, total or hash is changed.
Refuses to downgrade while any row exists: the older schema cannot hold it.

Revision ID: 0024
Revises: 0023
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain, tenancy
from esg_rag.meter_tables import rule_ddl

revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None

DEVICE, POINT, SETTING, EVENT, KEY, CALIBRATION, BATCH, READING, INCIDENT = TABLES = (
    'esg_device', 'esg_meter_point', 'esg_meter_setting', 'esg_meter_event', 'esg_device_key', 'esg_calibration', 'esg_reading_batch', 'esg_reading', 'esg_incident')
APPEND_ONLY = (POINT, SETTING, EVENT, CALIBRATION, BATCH, READING)


def upgrade():
    s = lambda name, n, null=False: sa.Column(name, sa.String(n), nullable=null)
    ts = lambda name, null=False: sa.Column(name, sa.DateTime(timezone=True), nullable=null)
    whole = lambda name: sa.Column(name, sa.Integer(), nullable=False)
    words = lambda name, null=False: sa.Column(name, sa.Text(), nullable=null)
    data = lambda name, null=False: sa.Column(name, sa.JSON(), nullable=null)
    org = lambda: sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'), nullable=False)
    key = lambda: (sa.Column('id', sa.String(36), primary_key=True), org())
    own = lambda table, column, target, short: sa.ForeignKeyConstraint(['organization_id', column], [f'{target}.organization_id', f'{target}.id'], name=f'fk_{table}_{short}')
    same = lambda table, column, target, short: sa.ForeignKeyConstraint(
        ['organization_id', column, 'origin'], [f'{target}.organization_id', f'{target}.id', f'{target}.origin'], name=f'fk_{table}_{short}')
    unique = lambda table, short, *columns: sa.UniqueConstraint(*columns, name=f'uq_{table}_{short}')
    check = lambda table, short, rule: sa.CheckConstraint(rule, name=f'ck_{table}_{short}')
    where = lambda rule: {'postgresql_where': sa.text(rule), 'sqlite_where': sa.text(rule)}
    ORIGIN = "origin IN ('PHYSICAL','SIMULATED')"

    op.create_table(
        DEVICE, *key(), s('facility_id', 36), s('origin', 10), s('role', 10), s('gateway_id', 36, True), s('name', 120), s('maker', 120), s('model', 120), s('serial', 120),
        s('firmware', 60, True), s('state', 12), s('state_by', 255, True), ts('state_at', True), s('created_by', 255), ts('created_at'),
        unique(DEVICE, 'org_id', 'organization_id', 'id'), unique(DEVICE, 'origin', 'organization_id', 'id', 'origin'), unique(DEVICE, 'serial', 'organization_id', 'maker', 'serial'),
        own(DEVICE, 'facility_id', 'esg_facility', 'facility'), same(DEVICE, 'gateway_id', DEVICE, 'gateway'),
        check(DEVICE, 'origin', ORIGIN), check(DEVICE, 'role', "role IN ('GATEWAY','METER')"), check(DEVICE, 'state', "state IN ('REGISTERED','IN_SERVICE','PAUSED','REMOVED')"),
        check(DEVICE, 'gateway', "role = 'METER' OR gateway_id IS NULL"), check(DEVICE, 'two_people', "state <> 'IN_SERVICE' OR state_by <> created_by"))
    op.create_table(
        POINT, *key(), s('facility_id', 36), s('code', 60), s('name', 200), s('kind', 30), s('unit', 10), s('origin', 10), s('created_by', 255), ts('created_at'),
        unique(POINT, 'org_id', 'organization_id', 'id'), unique(POINT, 'origin', 'organization_id', 'id', 'origin'), unique(POINT, 'code', 'organization_id', 'code'),
        own(POINT, 'facility_id', 'esg_facility', 'facility'), check(POINT, 'origin', ORIGIN))
    op.create_table(
        SETTING, *key(), s('point_id', 36), s('origin', 10), whole('version'), ts('valid_from'), s('parent_id', 36, True), s('device_id', 36), data('content'), words('reason'),
        s('created_by', 255), ts('created_at'),
        unique(SETTING, 'org_id', 'organization_id', 'id'), unique(SETTING, 'version', 'organization_id', 'point_id', 'version'),
        same(SETTING, 'point_id', POINT, 'point'), same(SETTING, 'device_id', DEVICE, 'device'), own(SETTING, 'parent_id', POINT, 'parent'),
        check(SETTING, 'parent', 'parent_id IS NULL OR parent_id <> point_id'), check(SETTING, 'version', 'version >= 1'))
    decided = "action IN ('APPROVED','REJECTED')"
    op.create_table(
        EVENT, *key(), s('subject', 12), s('subject_id', 36), s('action', 30), s('prepared_by', 255, True), s('person', 255), words('reason', True), data('data', True), ts('at'),
        check(EVENT, 'subject', "subject IN ('POINT','SETTING','DEVICE','KEY','CALIBRATION','BATCH','INCIDENT')"),
        check(EVENT, 'two_people', f'NOT ({decided}) OR (prepared_by IS NOT NULL AND prepared_by <> person)'))
    op.create_index(f'ix_{EVENT}_subject', EVENT, ['organization_id', 'subject_id', 'at'])
    op.create_index(f'uq_{EVENT}_decision', EVENT, ['organization_id', 'subject_id'], unique=True, **where(decided))
    op.create_table(
        KEY, *key(), s('device_id', 36), s('key_sha256', 64), s('last4', 4), s('public_key', 64, True), s('created_by', 255), ts('created_at'), ts('expires_at'),
        ts('revoked_at', True), s('revoked_by', 255, True),
        unique(KEY, 'hash', 'key_sha256'), own(KEY, 'device_id', DEVICE, 'device'), check(KEY, 'revoked', '(revoked_at IS NULL) = (revoked_by IS NULL)'))
    op.create_table(
        CALIBRATION, *key(), s('device_id', 36), s('origin', 10), sa.Column('calibrated_on', sa.Date(), nullable=False), sa.Column('valid_until', sa.Date(), nullable=False),
        s('laboratory', 200), s('certificate_no', 100), s('evidence_id', 36), data('points'), sa.Column('uncertainty_pct', sa.Numeric(12, 6)), s('created_by', 255), ts('created_at'),
        unique(CALIBRATION, 'org_id', 'organization_id', 'id'), same(CALIBRATION, 'device_id', DEVICE, 'device'),
        own(CALIBRATION, 'evidence_id', 'esg_evidence_document', 'evidence'), check(CALIBRATION, 'origin', "origin = 'PHYSICAL'"),
        check(CALIBRATION, 'dates', 'valid_until >= calibrated_on'))
    op.create_table(
        BATCH, *key(), s('device_id', 36), s('origin', 10), s('batch', 64), s('grade', 30), s('content_sha256', 64), s('signature_sha256', 64, True), ts('sent_at'), ts('received_at'),
        whole('received'), whole('stored'), whole('repeated'), whole('refused'), data('refusals'),
        unique(BATCH, 'org_id', 'organization_id', 'id'), unique(BATCH, 'number', 'organization_id', 'device_id', 'batch'), unique(BATCH, 'signature', 'signature_sha256'),
        same(BATCH, 'device_id', DEVICE, 'device'), check(BATCH, 'grade', "grade IN ('UNSIGNED','SIGNED_BY_REGISTERED_KEY','SIMULATED')"),
        check(BATCH, 'origin', "(origin = 'SIMULATED') = (grade = 'SIMULATED')"), check(BATCH, 'sum', 'stored + repeated + refused = received'))
    op.create_index(f'ix_{BATCH}_time', BATCH, ['organization_id', 'device_id', 'received_at'])
    op.create_table(
        READING, s('point_id', 36), ts('at'), org(), s('value', 32), s('origin', 10), s('batch_id', 36), ts('received_at'),
        sa.PrimaryKeyConstraint('point_id', 'at', name=f'pk_{READING}', postgresql_include=['organization_id', 'value', 'received_at']),
        same(READING, 'point_id', POINT, 'point'), own(READING, 'batch_id', BATCH, 'batch'))
    still = "state NOT IN ('RESOLVED','DISMISSED')"
    op.create_table(
        INCIDENT, *key(), s('facility_id', 36), s('subject', 12), s('subject_id', 36), s('origin', 10), s('rule', 40), s('rules_version', 40), s('severity', 6), s('state', 14),
        ts('first_at'), ts('last_at'), whole('findings'), data('details'), ts('detected_at'), s('acknowledged_by', 255, True), ts('acknowledged_at', True), s('assigned_to', 255, True),
        s('closed_by', 255, True), ts('closed_at', True), s('outcome', 20, True), words('close_reason', True),
        own(INCIDENT, 'facility_id', 'esg_facility', 'facility'), check(INCIDENT, 'state', "state IN ('DETECTED','OPEN','INVESTIGATING','RESOLVED','DISMISSED')"),
        check(INCIDENT, 'origin', ORIGIN), check(INCIDENT, 'severity', "severity IN ('high','medium','low')"), check(INCIDENT, 'subject', "subject IN ('POINT','DEVICE')"),
        check(INCIDENT, 'closed', f'({still}) = (closed_by IS NULL)'), check(INCIDENT, 'reason', 'closed_by IS NULL OR (outcome IS NOT NULL AND close_reason IS NOT NULL)'),
        check(INCIDENT, 'outcome', "outcome IS NULL OR outcome IN ('DEFECT_CONFIRMED','DATA_FAULT','EXPECTED','NOT_EXPLAINED')"))
    op.create_index(f'uq_{INCIDENT}_open', INCIDENT, ['organization_id', 'subject_id', 'rule'], unique=True, **where(still))
    op.create_index(f'ix_{INCIDENT}_time', INCIDENT, ['organization_id', 'first_at'])
    op.add_column('esg_activity_record', s('meter_point_id', 36, True))

    dialect, ddl = op.get_bind().dialect.name, []
    for table in TABLES:
        if table != READING:  # readings are always asked by point; an index on every row would double the space
            op.create_index(f'ix_{table}_organization_id', table, ['organization_id'])
    for table in APPEND_ONLY:
        ddl += audit_chain.append_only_ddl(dialect, table)
    if dialect == 'postgresql':
        ddl += tenancy.policy_ddl(list(TABLES))
    for sql in ddl:
        op.execute(sa.text(sql.replace(':', '\\:')))
    for sql in rule_ddl(dialect):
        op.get_bind().exec_driver_sql(sql)


def downgrade():
    bind = op.get_bind()
    for table in TABLES:
        rows = bind.execute(sa.text(f'SELECT count(*) FROM {table}')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} exist; the schema before 0024 cannot hold them')
    if bind.dialect.name == 'sqlite':
        for name in ('trg_esg_activity_meter_insert', 'trg_esg_activity_meter_update'):
            op.execute(f'DROP TRIGGER {name}')
    else:
        op.execute('DROP TRIGGER trg_esg_activity_meter ON esg_activity_record')
    op.drop_column('esg_activity_record', 'meter_point_id')
    for table in reversed(TABLES):
        op.drop_table(table)
    if bind.dialect.name != 'sqlite':
        for name in ('esg_activity_meter', 'esg_device_fixed'):
            op.execute(f'DROP FUNCTION {name}()')
