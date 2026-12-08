"""Dual-control period restatement request workflow

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-08 00:45:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'esg_period_restatement_request',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('organization_id', sa.String(length=36), nullable=False),
        sa.Column('period_id', sa.String(length=36), nullable=False),
        sa.Column('from_revision', sa.Integer(), nullable=False),
        sa.Column('to_revision', sa.Integer(), nullable=True),
        sa.Column('prior_snapshot_sha256', sa.String(length=64), nullable=True),
        sa.Column('trigger_category', sa.String(length=30), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.Column('requested_by', sa.String(length=255), nullable=False),
        sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('reviewed_by', sa.String(length=255), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('review_comment', sa.Text(), nullable=True),
        sa.CheckConstraint(
            "trigger_category IN ('ERROR_CORRECTION','STRUCTURAL_CHANGE','METHODOLOGY_UPDATE','AUDITOR_FINDING')",
            name='ck_esg_restate_req_trigger',
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED')",
            name='ck_esg_restate_req_status',
        ),
        sa.CheckConstraint(
            "reviewed_by IS NULL OR reviewed_by <> requested_by",
            name='ck_esg_restate_req_dual_control',
        ),
        sa.ForeignKeyConstraint(['organization_id'], ['esg_organization.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(
            ['organization_id', 'period_id'],
            ['esg_reporting_period.organization_id', 'esg_reporting_period.id'],
            name='fk_esg_restate_req_period',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_esg_period_restatement_request_organization_id'),
        'esg_period_restatement_request',
        ['organization_id'],
    )
    op.create_index(
        'ix_esg_restate_req_period_status',
        'esg_period_restatement_request',
        ['organization_id', 'period_id', 'status'],
    )


def downgrade():
    op.drop_index('ix_esg_restate_req_period_status', table_name='esg_period_restatement_request')
    op.drop_index(op.f('ix_esg_period_restatement_request_organization_id'), table_name='esg_period_restatement_request')
    op.drop_table('esg_period_restatement_request')
