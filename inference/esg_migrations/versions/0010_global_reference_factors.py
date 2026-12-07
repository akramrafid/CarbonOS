"""global reference factor registry provenance and partial uniqueness

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-29 01:06:00

Adds cryptographic source PDF pinning (source_file_sha256, source_page_number) and partial unique indexes on
esg_emission_factor so global reference factors (organization_id IS NULL) cannot duplicate across NULL rows in SQL.
"""
from alembic import op
import sqlalchemy as sa


revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    insp = sa.inspect(bind)
    cols = {c['name'] for c in insp.get_columns('esg_emission_factor')}
    checks = {ck['name'] for ck in insp.get_check_constraints('esg_emission_factor')}

    with op.batch_alter_table('esg_emission_factor') as batch_op:
        if 'provenance_class' not in cols:
            batch_op.add_column(
                sa.Column('provenance_class', sa.String(length=30), nullable=False, server_default='PUBLISHED')
            )
        if 'ck_esg_factor_provenance' not in checks:
            batch_op.create_check_constraint(
                'ck_esg_factor_provenance',
                "provenance_class IS NULL OR provenance_class IN ('SYNTHETIC','PUBLISHED','DERIVED_FROM_PUBLISHED','TEST')",
            )
        batch_op.add_column(sa.Column('source_file_sha256', sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column('source_page_number', sa.Integer(), nullable=True))
        batch_op.create_check_constraint(
            'ck_esg_factor_source_page_positive',
            'source_page_number IS NULL OR source_page_number >= 1',
        )
    op.create_index(
        'uq_esg_global_factor_ref',
        'esg_emission_factor',
        ['family', 'version', 'region', 'valid_from'],
        unique=True,
        sqlite_where=sa.text('organization_id IS NULL'),
        postgresql_where=sa.text('organization_id IS NULL'),
    )
    op.create_index(
        'uq_esg_tenant_factor_ref',
        'esg_emission_factor',
        ['organization_id', 'family', 'version', 'region', 'valid_from'],
        unique=True,
        sqlite_where=sa.text('organization_id IS NOT NULL'),
        postgresql_where=sa.text('organization_id IS NOT NULL'),
    )


def downgrade():
    op.drop_index('uq_esg_tenant_factor_ref', table_name='esg_emission_factor')
    op.drop_index('uq_esg_global_factor_ref', table_name='esg_emission_factor')
    with op.batch_alter_table('esg_emission_factor') as batch_op:
        batch_op.drop_constraint('ck_esg_factor_source_page_positive', type_='check')
        batch_op.drop_column('source_page_number')
        batch_op.drop_column('source_file_sha256')
        checks = {ck['name'] for ck in sa.inspect(op.get_bind()).get_check_constraints('esg_emission_factor')}
        cols = {c['name'] for c in sa.inspect(op.get_bind()).get_columns('esg_emission_factor')}
        if 'ck_esg_factor_provenance' in checks:
            batch_op.drop_constraint('ck_esg_factor_provenance', type_='check')
        if 'provenance_class' in cols:
            batch_op.drop_column('provenance_class')
