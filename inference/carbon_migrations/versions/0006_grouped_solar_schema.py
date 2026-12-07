"""Phase P2.3 Grouped Factory Solar schema (program, CPA factory instances, 15-min/hourly generation telemetry)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-08 00:35:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "solar_grouped_program" not in existing:
        op.create_table(
            "solar_grouped_program",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("methodology_code", sa.String(length=32), nullable=False),
            sa.Column("max_instance_kwp", sa.Float(), nullable=False),
            sa.Column("earliest_commissioning_date", sa.Date(), nullable=True),
            sa.Column("grid_region", sa.String(length=64), nullable=False),
            sa.Column("ef_grid_cm_tco2e_mwh", sa.Float(), nullable=False),
            sa.Column("ef_grid_om_tco2e_mwh", sa.Float(), nullable=True),
            sa.Column("ef_grid_bm_tco2e_mwh", sa.Float(), nullable=True),
            sa.Column("grid_factor_source_ref", sa.String(length=255), nullable=False),
            sa.Column("grid_factor_kind", sa.String(length=32), nullable=False),
            sa.Column("requires_prior_consideration", sa.Boolean(), nullable=False),
            sa.Column("created_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_solar_grouped_program_organization_id", "solar_grouped_program", ["organization_id"], unique=False)
        op.create_index("ix_solar_grouped_program_project_id", "solar_grouped_program", ["project_id"], unique=True)

    if "solar_factory_instance" not in existing:
        op.create_table(
            "solar_factory_instance",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("program_id", sa.String(length=36), nullable=False),
            sa.Column("cpa_code", sa.String(length=64), nullable=False),
            sa.Column("factory_legal_name", sa.String(length=255), nullable=False),
            sa.Column("trade_license_no", sa.String(length=128), nullable=True),
            sa.Column("esg_facility_id", sa.String(length=64), nullable=True),
            sa.Column("ownership_model", sa.String(length=32), nullable=False),
            sa.Column("grid_connection_type", sa.String(length=32), nullable=False),
            sa.Column("installed_kwp", sa.Float(), nullable=False),
            sa.Column("commissioning_date", sa.Date(), nullable=False),
            sa.Column("inverter_model", sa.String(length=128), nullable=False),
            sa.Column("meter_serial", sa.String(length=128), nullable=False),
            sa.Column("meter_accuracy_class", sa.String(length=32), nullable=False),
            sa.Column("calibration_expiry_date", sa.Date(), nullable=False),
            sa.Column("calibration_cert_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("sld_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("prior_consideration_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("gps_lat", sa.Float(), nullable=True),
            sa.Column("gps_lng", sa.Float(), nullable=True),
            sa.Column("carbon_rights_assigned", sa.Boolean(), nullable=False),
            sa.Column("no_irec_or_rec_declaration", sa.Boolean(), nullable=False),
            sa.Column("no_buyer_scope3_double_claim", sa.Boolean(), nullable=False),
            sa.Column("no_other_carbon_registry", sa.Boolean(), nullable=False),
            sa.Column("inclusion_status", sa.String(length=24), nullable=False),
            sa.Column("inclusion_deficiencies_json", sa.Text(), nullable=True),
            sa.Column("vvb_risk_tier", sa.String(length=24), nullable=False),
            sa.Column("created_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["calibration_cert_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["prior_consideration_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["program_id"], ["solar_grouped_program.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["sld_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("program_id", "cpa_code", name="uq_solar_instance_prog_cpa"),
        )
        op.create_index("ix_solar_factory_instance_organization_id", "solar_factory_instance", ["organization_id"], unique=False)
        op.create_index("ix_solar_factory_instance_project_id", "solar_factory_instance", ["project_id"], unique=False)
        op.create_index("ix_solar_factory_instance_program_id", "solar_factory_instance", ["program_id"], unique=False)
        op.create_index("ix_solar_factory_instance_inclusion_status", "solar_factory_instance", ["inclusion_status"], unique=False)

    if "solar_generation_interval" not in existing:
        op.create_table(
            "solar_generation_interval",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("instance_id", sa.String(length=36), nullable=False),
            sa.Column("interval_start_utc", sa.DateTime(), nullable=False),
            sa.Column("interval_end_utc", sa.DateTime(), nullable=False),
            sa.Column("net_mwh", sa.Float(), nullable=False),
            sa.Column("inverter_mwh", sa.Float(), nullable=True),
            sa.Column("irradiance_wm2", sa.Float(), nullable=True),
            sa.Column("cumulative_meter_kwh", sa.Float(), nullable=True),
            sa.Column("source_type", sa.String(length=32), nullable=False),
            sa.Column("qa_flag", sa.String(length=32), nullable=False),
            sa.Column("qa_detail", sa.Text(), nullable=True),
            sa.Column("raw_payload_sha256", sa.String(length=64), nullable=False),
            sa.Column("device_signature_hex", sa.String(length=128), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["instance_id"], ["solar_factory_instance.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("instance_id", "interval_start_utc", name="uq_solar_interval_inst_start"),
        )
        op.create_index("ix_solar_generation_interval_organization_id", "solar_generation_interval", ["organization_id"], unique=False)
        op.create_index("ix_solar_generation_interval_project_id", "solar_generation_interval", ["project_id"], unique=False)
        op.create_index("ix_solar_generation_interval_period_id", "solar_generation_interval", ["period_id"], unique=False)
        op.create_index("ix_solar_generation_interval_instance_id", "solar_generation_interval", ["instance_id"], unique=False)
        op.create_index("ix_solar_generation_interval_interval_start_utc", "solar_generation_interval", ["interval_start_utc"], unique=False)
        op.create_index("ix_solar_generation_interval_qa_flag", "solar_generation_interval", ["qa_flag"], unique=False)


def downgrade():
    for tbl in (
        "solar_generation_interval",
        "solar_factory_instance",
        "solar_grouped_program",
    ):
        op.drop_table(tbl)
