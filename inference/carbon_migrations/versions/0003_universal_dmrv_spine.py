"""Phase P2.0 universal dMRV spine tables (project, methodology profile, period, evidence vault, QA, VVB grants)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-08 00:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "dmrv_methodology_profile" not in existing:
        op.create_table(
            "dmrv_methodology_profile",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("methodology_code", sa.String(length=64), nullable=False),
            sa.Column("project_type", sa.String(length=32), nullable=False),
            sa.Column("version", sa.String(length=32), nullable=False),
            sa.Column("standard_body", sa.String(length=64), nullable=False),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("parameters_json", sa.Text(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_dmrv_methodology_profile_methodology_code", "dmrv_methodology_profile", ["methodology_code"], unique=True)
        op.create_index("ix_dmrv_methodology_profile_project_type", "dmrv_methodology_profile", ["project_type"], unique=False)

    if "dmrv_project" not in existing:
        op.create_table(
            "dmrv_project",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("created_by", sa.String(length=128), nullable=False),
            sa.Column("project_code", sa.String(length=64), nullable=False),
            sa.Column("project_name", sa.String(length=255), nullable=False),
            sa.Column("project_type", sa.String(length=32), nullable=False),
            sa.Column("methodology_code", sa.String(length=64), nullable=False),
            sa.Column("methodology_profile_id", sa.String(length=36), nullable=True),
            sa.Column("registry_target", sa.String(length=64), nullable=False),
            sa.Column("country", sa.String(length=8), nullable=False),
            sa.Column("division_district", sa.String(length=128), nullable=True),
            sa.Column("aoi_geojson", sa.Text(), nullable=True),
            sa.Column("crediting_start_date", sa.Date(), nullable=True),
            sa.Column("crediting_end_date", sa.Date(), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["methodology_profile_id"], ["dmrv_methodology_profile.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("organization_id", "project_code", name="uq_dmrv_project_org_code"),
        )
        op.create_index("ix_dmrv_project_organization_id", "dmrv_project", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_project_project_type", "dmrv_project", ["project_type"], unique=False)
        op.create_index("ix_dmrv_project_methodology_code", "dmrv_project", ["methodology_code"], unique=False)

    if "dmrv_monitoring_period" not in existing:
        op.create_table(
            "dmrv_monitoring_period",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_index", sa.Integer(), nullable=False),
            sa.Column("revision_number", sa.Integer(), nullable=False),
            sa.Column("parent_period_id", sa.String(length=36), nullable=True),
            sa.Column("start_date", sa.Date(), nullable=False),
            sa.Column("end_date", sa.Date(), nullable=False),
            sa.Column("state", sa.String(length=32), nullable=False),
            sa.Column("prepared_by", sa.String(length=128), nullable=True),
            sa.Column("submitted_at", sa.DateTime(), nullable=True),
            sa.Column("approved_by", sa.String(length=128), nullable=True),
            sa.Column("approved_at", sa.DateTime(), nullable=True),
            sa.Column("approval_note", sa.Text(), nullable=True),
            sa.Column("restatement_reason", sa.Text(), nullable=True),
            sa.Column("quantification_json", sa.Text(), nullable=True),
            sa.Column("locked_sha256", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["parent_period_id"], ["dmrv_monitoring_period.id"]),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "period_index", "revision_number", name="uq_dmrv_period_proj_idx_rev"),
        )
        op.create_index("ix_dmrv_monitoring_period_organization_id", "dmrv_monitoring_period", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_monitoring_period_project_id", "dmrv_monitoring_period", ["project_id"], unique=False)
        op.create_index("ix_dmrv_monitoring_period_state", "dmrv_monitoring_period", ["state"], unique=False)

    if "dmrv_evidence_artifact" not in existing:
        op.create_table(
            "dmrv_evidence_artifact",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("artifact_type", sa.String(length=32), nullable=False),
            sa.Column("file_name", sa.String(length=255), nullable=False),
            sa.Column("content_type", sa.String(length=128), nullable=False),
            sa.Column("byte_size", sa.Integer(), nullable=False),
            sa.Column("storage_uri", sa.Text(), nullable=False),
            sa.Column("sha256", sa.String(length=64), nullable=False),
            sa.Column("captured_at", sa.DateTime(), nullable=True),
            sa.Column("gps_lat", sa.Float(), nullable=True),
            sa.Column("gps_lng", sa.Float(), nullable=True),
            sa.Column("device_id", sa.String(length=128), nullable=True),
            sa.Column("metadata_json", sa.Text(), nullable=True),
            sa.Column("uploaded_by", sa.String(length=128), nullable=False),
            sa.Column("immutable", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_dmrv_evidence_artifact_organization_id", "dmrv_evidence_artifact", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_evidence_artifact_project_id", "dmrv_evidence_artifact", ["project_id"], unique=False)
        op.create_index("ix_dmrv_evidence_artifact_period_id", "dmrv_evidence_artifact", ["period_id"], unique=False)
        op.create_index("ix_dmrv_evidence_artifact_artifact_type", "dmrv_evidence_artifact", ["artifact_type"], unique=False)
        op.create_index("ix_dmrv_evidence_artifact_sha256", "dmrv_evidence_artifact", ["sha256"], unique=False)

    if "dmrv_qa_finding" not in existing:
        op.create_table(
            "dmrv_qa_finding",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=False),
            sa.Column("rule_code", sa.String(length=64), nullable=False),
            sa.Column("severity", sa.String(length=16), nullable=False),
            sa.Column("field_ref", sa.String(length=255), nullable=True),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=16), nullable=False),
            sa.Column("raised_by", sa.String(length=128), nullable=False),
            sa.Column("resolver_sub", sa.String(length=128), nullable=True),
            sa.Column("resolution_note", sa.Text(), nullable=True),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_dmrv_qa_finding_organization_id", "dmrv_qa_finding", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_qa_finding_period_id", "dmrv_qa_finding", ["period_id"], unique=False)
        op.create_index("ix_dmrv_qa_finding_rule_code", "dmrv_qa_finding", ["rule_code"], unique=False)

    if "dmrv_vvb_access_grant" not in existing:
        op.create_table(
            "dmrv_vvb_access_grant",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("vvb_organization", sa.String(length=255), nullable=False),
            sa.Column("vvb_reviewer_email", sa.String(length=255), nullable=False),
            sa.Column("accreditation_ref", sa.String(length=128), nullable=True),
            sa.Column("token_sha256", sa.String(length=64), nullable=False),
            sa.Column("issued_by", sa.String(length=128), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=False),
            sa.Column("is_revoked", sa.Boolean(), nullable=False),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("revoked_by", sa.String(length=128), nullable=True),
            sa.Column("access_count", sa.Integer(), nullable=False),
            sa.Column("last_accessed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_dmrv_vvb_access_grant_organization_id", "dmrv_vvb_access_grant", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_vvb_access_grant_project_id", "dmrv_vvb_access_grant", ["project_id"], unique=False)
        op.create_index("ix_dmrv_vvb_access_grant_token_sha256", "dmrv_vvb_access_grant", ["token_sha256"], unique=True)

    if "dmrv_vvb_review_comment" not in existing:
        op.create_table(
            "dmrv_vvb_review_comment",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=False),
            sa.Column("grant_id", sa.String(length=36), nullable=True),
            sa.Column("vvb_organization", sa.String(length=255), nullable=False),
            sa.Column("reviewer_email", sa.String(length=255), nullable=False),
            sa.Column("comment_type", sa.String(length=32), nullable=False),
            sa.Column("finding_ref", sa.String(length=128), nullable=True),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["grant_id"], ["dmrv_vvb_access_grant.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_dmrv_vvb_review_comment_organization_id", "dmrv_vvb_review_comment", ["organization_id"], unique=False)
        op.create_index("ix_dmrv_vvb_review_comment_project_id", "dmrv_vvb_review_comment", ["project_id"], unique=False)
        op.create_index("ix_dmrv_vvb_review_comment_period_id", "dmrv_vvb_review_comment", ["period_id"], unique=False)


def downgrade():
    for tbl in (
        "dmrv_vvb_review_comment",
        "dmrv_vvb_access_grant",
        "dmrv_qa_finding",
        "dmrv_evidence_artifact",
        "dmrv_monitoring_period",
        "dmrv_project",
        "dmrv_methodology_profile",
    ):
        op.drop_table(tbl)
