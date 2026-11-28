"""dual-control membership lineage, canonical verified email, and reviewer roles

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-29 01:06:01

Tracks invitation ancestry (invited_by_sub) and canonicalized verified email identity on esg_membership, and adds
review-only roles (sustainability_controller, external_reviewer) to enforce independent dual-control approvals.
"""
from alembic import op
import sqlalchemy as sa


revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

_OLD_ROLES_CK = (
    "role IN ('org_owner','esg_admin','data_contributor','facility_manager',"
    "'auditor','executive_viewer','supplier_collaborator')"
)
_NEW_ROLES_CK = (
    "role IN ('org_owner','esg_admin','data_contributor','facility_manager',"
    "'auditor','sustainability_controller','external_reviewer','executive_viewer','supplier_collaborator')"
)


def upgrade():
    with op.batch_alter_table('esg_membership') as batch_op:
        batch_op.add_column(sa.Column('invited_by_sub', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('verified_email', sa.String(length=320), nullable=True))
        batch_op.add_column(sa.Column('canonical_email', sa.String(length=320), nullable=True))
        batch_op.drop_constraint('ck_esg_membership_role', type_='check')
        batch_op.create_check_constraint('ck_esg_membership_role', _NEW_ROLES_CK)
    op.create_index('ix_esg_membership_org_invited_by', 'esg_membership', ['organization_id', 'invited_by_sub'], unique=False)
    op.create_index('ix_esg_membership_org_canonical_email', 'esg_membership', ['organization_id', 'canonical_email'], unique=False)


def downgrade():
    op.drop_index('ix_esg_membership_org_canonical_email', table_name='esg_membership')
    op.drop_index('ix_esg_membership_org_invited_by', table_name='esg_membership')
    with op.batch_alter_table('esg_membership') as batch_op:
        batch_op.drop_constraint('ck_esg_membership_role', type_='check')
        batch_op.create_check_constraint('ck_esg_membership_role', _OLD_ROLES_CK)
        batch_op.drop_column('canonical_email')
        batch_op.drop_column('verified_email')
        batch_op.drop_column('invited_by_sub')
