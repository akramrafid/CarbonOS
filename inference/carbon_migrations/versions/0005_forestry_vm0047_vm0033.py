"""Phase P2.2 Forestry ARR (VM0047) & Mangrove (VM0033) strata, plots, trees, soil cores, and multi-epoch deltas

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-08 00:25:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "forestry_stratum" not in existing:
        op.create_table(
            "forestry_stratum",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("stratum_code", sa.String(length=64), nullable=False),
            sa.Column("stratum_name", sa.String(length=255), nullable=False),
            sa.Column("eco_zone", sa.String(length=48), nullable=False),
            sa.Column("allometric_model", sa.String(length=32), nullable=False),
            sa.Column("area_ha", sa.Float(), nullable=False),
            sa.Column("root_to_shoot_ratio", sa.Float(), nullable=False),
            sa.Column("carbon_fraction", sa.Float(), nullable=False),
            sa.Column("buffer_pool_pct", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "stratum_code", name="uq_forestry_stratum_proj_code"),
        )
        op.create_index("ix_forestry_stratum_organization_id", "forestry_stratum", ["organization_id"], unique=False)
        op.create_index("ix_forestry_stratum_project_id", "forestry_stratum", ["project_id"], unique=False)

    if "forestry_sample_plot" not in existing:
        op.create_table(
            "forestry_sample_plot",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=False),
            sa.Column("stratum_id", sa.String(length=36), nullable=False),
            sa.Column("plot_code", sa.String(length=64), nullable=False),
            sa.Column("measurement_date", sa.Date(), nullable=False),
            sa.Column("center_lat", sa.Float(), nullable=False),
            sa.Column("center_lng", sa.Float(), nullable=False),
            sa.Column("gps_accuracy_m", sa.Float(), nullable=False),
            sa.Column("plot_radius_m", sa.Float(), nullable=False),
            sa.Column("qa_remeasurement", sa.Boolean(), nullable=False),
            sa.Column("deadwood_tc_ha", sa.Float(), nullable=False),
            sa.Column("litter_tc_ha", sa.Float(), nullable=False),
            sa.Column("tidal_regime", sa.String(length=32), nullable=True),
            sa.Column("porewater_salinity_ppt", sa.Float(), nullable=True),
            sa.Column("redox_eh_mv", sa.Float(), nullable=True),
            sa.Column("water_table_cm", sa.Float(), nullable=True),
            sa.Column("field_sheet_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["field_sheet_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["stratum_id"], ["forestry_stratum.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("period_id", "plot_code", name="uq_forestry_plot_period_code"),
        )
        op.create_index("ix_forestry_sample_plot_organization_id", "forestry_sample_plot", ["organization_id"], unique=False)
        op.create_index("ix_forestry_sample_plot_project_id", "forestry_sample_plot", ["project_id"], unique=False)
        op.create_index("ix_forestry_sample_plot_period_id", "forestry_sample_plot", ["period_id"], unique=False)
        op.create_index("ix_forestry_sample_plot_stratum_id", "forestry_sample_plot", ["stratum_id"], unique=False)

    if "forestry_plot_tree" not in existing:
        op.create_table(
            "forestry_plot_tree",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("plot_id", sa.String(length=36), nullable=False),
            sa.Column("tree_tag", sa.String(length=32), nullable=False),
            sa.Column("species", sa.String(length=128), nullable=False),
            sa.Column("dbh_cm", sa.Float(), nullable=False),
            sa.Column("height_m", sa.Float(), nullable=False),
            sa.Column("wood_density_g_cm3", sa.Float(), nullable=False),
            sa.Column("live_status", sa.String(length=24), nullable=False),
            sa.Column("decay_class", sa.Integer(), nullable=True),
            sa.Column("subplot_radius_m", sa.Float(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["plot_id"], ["forestry_sample_plot.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_forestry_plot_tree_organization_id", "forestry_plot_tree", ["organization_id"], unique=False)
        op.create_index("ix_forestry_plot_tree_plot_id", "forestry_plot_tree", ["plot_id"], unique=False)

    if "forestry_soil_core" not in existing:
        op.create_table(
            "forestry_soil_core",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("plot_id", sa.String(length=36), nullable=False),
            sa.Column("sample_qr_code", sa.String(length=64), nullable=False),
            sa.Column("depth_interval_cm", sa.String(length=24), nullable=False),
            sa.Column("depth_thickness_cm", sa.Float(), nullable=False),
            sa.Column("bulk_density_g_cm3", sa.Float(), nullable=False),
            sa.Column("organic_carbon_pct", sa.Float(), nullable=False),
            sa.Column("analysis_method", sa.String(length=32), nullable=False),
            sa.Column("acid_pretreated", sa.Boolean(), nullable=False),
            sa.Column("is_blind_duplicate", sa.Boolean(), nullable=False),
            sa.Column("lab_iso_17025_id", sa.String(length=128), nullable=True),
            sa.Column("cert_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["cert_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["plot_id"], ["forestry_sample_plot.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_forestry_soil_core_organization_id", "forestry_soil_core", ["organization_id"], unique=False)
        op.create_index("ix_forestry_soil_core_plot_id", "forestry_soil_core", ["plot_id"], unique=False)

    if "forestry_epoch_delta" not in existing:
        op.create_table(
            "forestry_epoch_delta",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("baseline_period_id", sa.String(length=36), nullable=False),
            sa.Column("current_period_id", sa.String(length=36), nullable=False),
            sa.Column("methodology_code", sa.String(length=32), nullable=False),
            sa.Column("elapsed_years", sa.Float(), nullable=False),
            sa.Column("delta_project_tco2e", sa.Float(), nullable=False),
            sa.Column("delta_baseline_tco2e", sa.Float(), nullable=False),
            sa.Column("non_co2_emissions_tco2e", sa.Float(), nullable=False),
            sa.Column("leakage_tco2e", sa.Float(), nullable=False),
            sa.Column("buffer_withheld_tco2e", sa.Float(), nullable=False),
            sa.Column("uncertainty_deduction_tco2e", sa.Float(), nullable=False),
            sa.Column("net_draft_removals_tco2e", sa.Float(), nullable=False),
            sa.Column("rme_90_pct", sa.Float(), nullable=True),
            sa.Column("breakdown_json", sa.Text(), nullable=False),
            sa.Column("computed_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["baseline_period_id"], ["dmrv_monitoring_period.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["current_period_id"], ["dmrv_monitoring_period.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_forestry_epoch_delta_organization_id", "forestry_epoch_delta", ["organization_id"], unique=False)
        op.create_index("ix_forestry_epoch_delta_project_id", "forestry_epoch_delta", ["project_id"], unique=False)
        op.create_index("ix_forestry_epoch_delta_baseline_period_id", "forestry_epoch_delta", ["baseline_period_id"], unique=False)
        op.create_index("ix_forestry_epoch_delta_current_period_id", "forestry_epoch_delta", ["current_period_id"], unique=False)


def downgrade():
    for tbl in (
        "forestry_epoch_delta",
        "forestry_soil_core",
        "forestry_plot_tree",
        "forestry_sample_plot",
        "forestry_stratum",
    ):
        op.drop_table(tbl)
