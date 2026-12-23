"""Methodology 1.5: uncertainty checks, joint control, factor lifecycle, Scope 3 allocation, versioned base year

Adds columns, tables and checks. No existing value is changed: locked reports, runs, lines and audit events keep every
byte. The one base-year row an organization may have becomes version 1, marked as entered by one person.

Refuses to run when a stored uncertainty is outside 0-1000 % or one period has two pending restatement requests: those
rows need a person. Refuses to downgrade when rows exist that the older schema cannot hold.

Revision ID: 0016
Revises: 0015
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import audit_chain

revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None

KG = sa.Numeric(28, 6)
PCT = "uncertainty_pct IS NULL OR (uncertainty_pct >= 0 AND uncertainty_pct <= 1000)"
JOINT = "joint_financial_share_pct IS NULL OR (joint_financial_share_pct > 0 AND joint_financial_share_pct < 100)"
CHECKED = {"esg_activity_record": "ck_esg_activity_uncertainty", "esg_emission_factor": "ck_esg_factor_uncertainty",
           "esg_scope3_record": "ck_esg_scope3_uncertainty"}
OLD_KINDS = ("grid_average", "grid_combined_margin", "supplier_specific", "residual_mix")
CHAIN_KINDS = ("upstream_fuel", "upstream_energy", "td_loss", "scope3_activity")
CHANGE_KINDS = ("acquisition", "divestment", "merger", "operational_control_change", "financial_control_change",
                "equity_share_change", "outsourcing", "insourcing", "methodology_change", "data_correction")


def _in(column, values):
    return f"{column} IN ('" + "','".join(values) + "')"


def ts(name, **kw):
    return sa.Column(name, sa.DateTime(timezone=True), **kw)


FACTOR_COLUMNS = lambda: [
    sa.Column('source_version', sa.String(100)), sa.Column('methodology', sa.Text()),
    sa.Column('uncertainty_source', sa.Text()), sa.Column('correlations', sa.JSON()),
    sa.Column('reviewed_by', sa.String(255)), sa.Column('review_comment', sa.Text()),
    sa.Column('superseded_by_id', sa.String(36)), sa.Column('retire_requested_by', sa.String(255)),
    ts('retire_requested_at'), sa.Column('retire_reason', sa.Text()), sa.Column('retired_by', sa.String(255)),
    ts('retired_at')]
SCOPE3_COLUMNS = lambda: [
    sa.Column('factor_id', sa.String(36)), sa.Column('gwp_basis', sa.String(10)),
    sa.Column('activity_start', sa.Date()), sa.Column('activity_end', sa.Date()),
    sa.Column('share_note', sa.String(500)), sa.Column('source_ref', sa.String(200)),
    sa.Column('source_document_id', sa.String(36))]
RUN_COLUMNS = lambda: [sa.Column('scope3_kg', KG), sa.Column('scope3', sa.JSON()), sa.Column('energy', sa.JSON()),
                       sa.Column('base_year', sa.JSON()), sa.Column('combined_uncertainty', sa.JSON())]
POLICY_COLUMNS = lambda: [
    sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
    sa.Column('status', sa.String(12), nullable=False, server_default='APPROVED'),
    sa.Column('cumulative_basis', sa.String(5), nullable=False, server_default='gross'),
    sa.Column('source', sa.String(12), nullable=False, server_default='ENTERED'),
    sa.Column('snapshot_id', sa.String(36)), sa.Column('evidence', sa.Text()), sa.Column('reason', sa.Text()),
    sa.Column('reviewed_by', sa.String(255)), ts('reviewed_at'), sa.Column('review_comment', sa.Text())]


def _refuse(conn, sql, message):
    n = conn.execute(sa.text(sql)).scalar()
    if n:
        raise RuntimeError(f"{n} {message}")


def _partial(name, table, columns, where):
    op.create_index(name, table, columns, unique=True, sqlite_where=sa.text(where), postgresql_where=sa.text(where))


def upgrade():
    conn = op.get_bind()
    for table in CHECKED:
        _refuse(conn, f"SELECT count(*) FROM {table} WHERE NOT ({PCT})",
                f"row(s) of {table} hold an uncertainty outside 0-1000 %; correct them with their owner first")
    _refuse(conn, "SELECT count(*) FROM (SELECT period_id FROM esg_period_restatement_request WHERE status = 'PENDING' "
                  "GROUP BY period_id HAVING count(*) > 1) t", "period(s) have two pending restatement requests; decide one")

    for table, name in (('esg_facility', 'ck_esg_facility_joint_share'),
                        ('esg_facility_ownership', 'ck_esg_fac_ownership_joint_share')):
        with op.batch_alter_table(table) as b:
            b.add_column(sa.Column('joint_financial_share_pct', sa.Numeric(7, 4)))
            b.create_check_constraint(name, JOINT)
    with op.batch_alter_table('esg_contractual_instrument') as b:
        b.add_column(sa.Column('uncertainty_pct', sa.Numeric(12, 6)))
        b.create_check_constraint('ck_esg_instrument_uncertainty', PCT)
    with op.batch_alter_table('esg_activity_record') as b:
        b.create_check_constraint('ck_esg_activity_uncertainty', PCT)

    with op.batch_alter_table('esg_emission_factor') as b:
        for c in FACTOR_COLUMNS():
            b.add_column(c)
        b.create_foreign_key('fk_esg_factor_superseded_by', 'esg_emission_factor', ['superseded_by_id'], ['id'])
        for name in ('ck_esg_factor_status', 'ck_esg_factor_method', 'ck_esg_factor_kind'):
            b.drop_constraint(name, type_='check')
        b.create_check_constraint('ck_esg_factor_status', _in("status", ("DRAFT", "APPROVED", "REJECTED", "SUPERSEDED", "RETIRED")))
        b.create_check_constraint('ck_esg_factor_method', _in("method", ("direct", "location", "market", "scope3")))
        b.create_check_constraint('ck_esg_factor_kind', "factor_kind IS NULL OR " + _in("factor_kind", OLD_KINDS + CHAIN_KINDS))
        b.create_check_constraint('ck_esg_factor_scope3_kind',
                                  "(method = 'scope3') = (factor_kind IS NOT NULL AND " + _in("factor_kind", CHAIN_KINDS) + ")")
        b.create_check_constraint('ck_esg_factor_review_dual_control', "reviewed_by IS NULL OR reviewed_by <> created_by")
        b.create_check_constraint('ck_esg_factor_retire_dual_control', "retired_by IS NULL OR retired_by <> retire_requested_by")
        b.create_check_constraint('ck_esg_factor_uncertainty', PCT)

    with op.batch_alter_table('esg_scope3_record') as b:
        for c in SCOPE3_COLUMNS():
            b.add_column(c)
        b.create_foreign_key('fk_esg_scope3_factor', 'esg_emission_factor', ['factor_id'], ['id'])
        b.create_check_constraint('ck_esg_scope3_dates', "activity_end >= activity_start")
        b.create_check_constraint('ck_esg_scope3_uncertainty', PCT)

    with op.batch_alter_table('esg_calculation_run') as b:
        for c in RUN_COLUMNS():
            b.add_column(c)
    with op.batch_alter_table('esg_calculation_line') as b:
        b.add_column(sa.Column('organization_id', sa.String(36)))
    op.execute("UPDATE esg_calculation_line SET organization_id = (SELECT r.organization_id FROM esg_calculation_run r "
               "WHERE r.id = esg_calculation_line.run_id)")
    if conn.dialect.name == 'postgresql':  # the single-column key is replaced by one that includes the organization
        op.execute("ALTER TABLE esg_calculation_line DROP CONSTRAINT IF EXISTS esg_calculation_line_run_id_fkey")
    with op.batch_alter_table('esg_calculation_line') as b:
        b.alter_column('organization_id', existing_type=sa.String(36), nullable=False)
        b.create_foreign_key('fk_esg_calc_line_org', 'esg_organization', ['organization_id'], ['id'], ondelete='CASCADE')
        b.create_foreign_key('fk_esg_calc_line_run', 'esg_calculation_run', ['organization_id', 'run_id'],
                             ['organization_id', 'id'], ondelete='CASCADE')
        b.create_index('ix_esg_calculation_line_organization_id', ['organization_id'])
    _partial('uq_esg_restate_req_pending', 'esg_period_restatement_request', ['period_id'], "status = 'PENDING'")

    with op.batch_alter_table('esg_base_year_policy') as b:
        for c in POLICY_COLUMNS():
            b.add_column(c)
        b.alter_column('base_year_scope3_tco2e', existing_type=KG, nullable=True)
        b.drop_constraint('uq_esg_base_year_org', type_='unique')
        b.create_unique_constraint('uq_esg_base_year_org_id', ['organization_id', 'id'])
        b.create_unique_constraint('uq_esg_base_year_org_version', ['organization_id', 'version'])
        b.create_foreign_key('fk_esg_base_year_snapshot', 'esg_report_snapshot', ['snapshot_id'], ['id'])
        b.create_check_constraint('ck_esg_base_year_status', _in("status", ("PENDING", "APPROVED", "REJECTED", "SUPERSEDED")))
        b.create_check_constraint('ck_esg_base_year_source', _in("source", ("SNAPSHOT", "ENTERED", "RESTATEMENT")))
        b.create_check_constraint('ck_esg_base_year_basis', _in("cumulative_basis", ("gross", "net")))
        b.create_check_constraint('ck_esg_base_year_dual_control', "reviewed_by IS NULL OR reviewed_by <> updated_by")
    with op.batch_alter_table('esg_base_year_policy') as b:  # defaults were for the existing row only
        for name, type_ in (('version', sa.Integer()), ('status', sa.String(12)), ('cumulative_basis', sa.String(5)),
                            ('source', sa.String(12))):
            b.alter_column(name, existing_type=type_, existing_nullable=False, server_default=None)
    _partial('uq_esg_base_year_current', 'esg_base_year_policy', ['organization_id'], "status = 'APPROVED'")
    _partial('uq_esg_base_year_pending', 'esg_base_year_policy', ['organization_id'], "status = 'PENDING'")

    org = lambda: sa.Column('organization_id', sa.String(36), sa.ForeignKey('esg_organization.id', ondelete='CASCADE'),
                            nullable=False)
    op.create_table(
        'esg_base_year_restatement',
        sa.Column('id', sa.String(36), primary_key=True), org(),
        sa.Column('from_version', sa.Integer(), nullable=False), sa.Column('to_version', sa.Integer()),
        sa.Column('assessment', sa.JSON(), nullable=False), sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.String(12), nullable=False), sa.Column('requested_by', sa.String(255), nullable=False),
        ts('requested_at', nullable=False), sa.Column('reviewed_by', sa.String(255)), ts('reviewed_at'),
        sa.Column('review_comment', sa.Text()),
        sa.UniqueConstraint('organization_id', 'id', name='uq_esg_base_year_restatement_org_id'),
        sa.CheckConstraint(_in("status", ("PENDING", "APPROVED", "REJECTED")), name='ck_esg_base_year_restatement_status'),
        sa.CheckConstraint("reviewed_by IS NULL OR reviewed_by <> requested_by",
                           name='ck_esg_base_year_restatement_dual_control'))
    op.create_index('ix_esg_base_year_restatement_organization_id', 'esg_base_year_restatement', ['organization_id'])
    _partial('uq_esg_base_year_restatement_pending', 'esg_base_year_restatement', ['organization_id'], "status = 'PENDING'")
    op.create_table(
        'esg_base_year_change',
        sa.Column('id', sa.String(36), primary_key=True), org(),
        sa.Column('kind', sa.String(30), nullable=False), sa.Column('facility_id', sa.String(36)),
        sa.Column('ownership_id', sa.String(36), sa.ForeignKey('esg_facility_ownership.id')),
        sa.Column('effective_date', sa.Date(), nullable=False),
        sa.Column('scope1_tco2e', KG), sa.Column('scope2_tco2e', KG), sa.Column('scope3_tco2e', KG),
        sa.Column('share_before', sa.Numeric(12, 8), nullable=False),
        sa.Column('share_after', sa.Numeric(12, 8), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False), sa.Column('evidence_ref', sa.Text(), nullable=False),
        sa.Column('status', sa.String(12), nullable=False), sa.Column('restatement_id', sa.String(36)),
        sa.Column('created_by', sa.String(255), nullable=False), ts('created_at', nullable=False),
        sa.Column('reviewed_by', sa.String(255)), ts('reviewed_at'), sa.Column('review_comment', sa.Text()),
        sa.ForeignKeyConstraint(['organization_id', 'facility_id'], ['esg_facility.organization_id', 'esg_facility.id'],
                                name='fk_esg_base_year_change_facility'),
        sa.ForeignKeyConstraint(['organization_id', 'restatement_id'],
                                ['esg_base_year_restatement.organization_id', 'esg_base_year_restatement.id'],
                                name='fk_esg_base_year_change_restatement'),
        sa.CheckConstraint(_in("kind", CHANGE_KINDS), name='ck_esg_base_year_change_kind'),
        sa.CheckConstraint(_in("status", ("PENDING", "APPROVED", "REJECTED", "APPLIED")), name='ck_esg_base_year_change_status'),
        sa.CheckConstraint("reviewed_by IS NULL OR reviewed_by <> created_by", name='ck_esg_base_year_change_dual_control'),
        sa.CheckConstraint("share_before >= 0 AND share_before <= 1 AND share_after >= 0 AND share_after <= 1",
                           name='ck_esg_base_year_change_shares'))
    op.create_index('ix_esg_base_year_change_organization_id', 'esg_base_year_change', ['organization_id'])
    _partial('uq_esg_base_year_change_ownership', 'esg_base_year_change', ['ownership_id', 'effective_date'], "status <> 'REJECTED'")
    for sql in audit_chain.ledger_trigger_ddl(conn.dialect.name):
        op.execute(sa.text(sql.replace(':', '\\:')))


def downgrade():
    conn = op.get_bind()
    for table, message in (('esg_base_year_change', "base-year change(s)"), ('esg_base_year_restatement', "base-year restatement(s)")):
        _refuse(conn, f"SELECT count(*) FROM {table}", f"{message} exist; the schema before 0016 cannot hold them")
    _refuse(conn, "SELECT count(*) FROM esg_base_year_policy WHERE version > 1 OR status <> 'APPROVED' OR "
                  "base_year_scope3_tco2e IS NULL", "base-year version(s) cannot be held by the schema before 0016")
    _refuse(conn, "SELECT count(*) FROM esg_emission_factor WHERE method = 'scope3' OR correlations IS NOT NULL",
            "Scope 3 or correlated factor(s) cannot be held by the schema before 0016")
    _refuse(conn, "SELECT count(*) FROM esg_facility f LEFT JOIN esg_facility_ownership o ON o.facility_id = f.id "
                  "WHERE f.joint_financial_share_pct IS NOT NULL OR o.joint_financial_share_pct IS NOT NULL",
            "facility(ies) under joint financial control cannot be held by the schema before 0016")
    for sql in audit_chain.drop_ledger_trigger_ddl(conn.dialect.name):
        op.execute(sql)
    op.drop_table('esg_base_year_change')
    op.drop_table('esg_base_year_restatement')
    op.drop_index('uq_esg_base_year_pending', 'esg_base_year_policy')
    op.drop_index('uq_esg_base_year_current', 'esg_base_year_policy')
    with op.batch_alter_table('esg_base_year_policy') as b:
        for name in ('ck_esg_base_year_dual_control', 'ck_esg_base_year_basis', 'ck_esg_base_year_source', 'ck_esg_base_year_status'):
            b.drop_constraint(name, type_='check')
        b.drop_constraint('fk_esg_base_year_snapshot', type_='foreignkey')
        b.drop_constraint('uq_esg_base_year_org_version', type_='unique')
        b.drop_constraint('uq_esg_base_year_org_id', type_='unique')
        b.create_unique_constraint('uq_esg_base_year_org', ['organization_id'])
        b.alter_column('base_year_scope3_tco2e', existing_type=KG, nullable=False)
        for c in POLICY_COLUMNS():
            b.drop_column(c.name)
    op.drop_index('uq_esg_restate_req_pending', 'esg_period_restatement_request')
    with op.batch_alter_table('esg_calculation_line') as b:
        b.drop_index('ix_esg_calculation_line_organization_id')
        b.drop_constraint('fk_esg_calc_line_run', type_='foreignkey')
        b.drop_constraint('fk_esg_calc_line_org', type_='foreignkey')
        b.drop_column('organization_id')
    if conn.dialect.name == 'postgresql':
        op.create_foreign_key('esg_calculation_line_run_id_fkey', 'esg_calculation_line', 'esg_calculation_run',
                              ['run_id'], ['id'], ondelete='CASCADE')
    with op.batch_alter_table('esg_calculation_run') as b:
        for c in RUN_COLUMNS():
            b.drop_column(c.name)
    with op.batch_alter_table('esg_scope3_record') as b:
        b.drop_constraint('ck_esg_scope3_uncertainty', type_='check')
        b.drop_constraint('ck_esg_scope3_dates', type_='check')
        b.drop_constraint('fk_esg_scope3_factor', type_='foreignkey')
        for c in SCOPE3_COLUMNS():
            b.drop_column(c.name)
    op.execute("UPDATE esg_emission_factor SET status = 'RETIRED' WHERE status IN ('REJECTED', 'SUPERSEDED')")
    with op.batch_alter_table('esg_emission_factor') as b:
        for name in ('ck_esg_factor_uncertainty', 'ck_esg_factor_retire_dual_control', 'ck_esg_factor_review_dual_control',
                     'ck_esg_factor_scope3_kind', 'ck_esg_factor_kind', 'ck_esg_factor_method', 'ck_esg_factor_status'):
            b.drop_constraint(name, type_='check')
        b.drop_constraint('fk_esg_factor_superseded_by', type_='foreignkey')
        for c in FACTOR_COLUMNS():
            b.drop_column(c.name)
        b.create_check_constraint('ck_esg_factor_status', _in("status", ("DRAFT", "APPROVED", "RETIRED")))
        b.create_check_constraint('ck_esg_factor_method', _in("method", ("direct", "location", "market")))
        b.create_check_constraint('ck_esg_factor_kind', "factor_kind IS NULL OR " + _in("factor_kind", OLD_KINDS))
    with op.batch_alter_table('esg_activity_record') as b:
        b.drop_constraint('ck_esg_activity_uncertainty', type_='check')
    with op.batch_alter_table('esg_contractual_instrument') as b:
        b.drop_constraint('ck_esg_instrument_uncertainty', type_='check')
        b.drop_column('uncertainty_pct')
    for table, name in (('esg_facility', 'ck_esg_facility_joint_share'),
                        ('esg_facility_ownership', 'ck_esg_fac_ownership_joint_share')):
        with op.batch_alter_table(table) as b:
            b.drop_constraint(name, type_='check')
            b.drop_column('joint_financial_share_pct')
