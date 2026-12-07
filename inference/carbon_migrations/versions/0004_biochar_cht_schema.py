"""Phase P2.1 Boichitra CHT Biochar schema (farmers, land categories A/B/C, bilingual FPIC agreements, feedstock, pyrolysis, lab certs, soil applications)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-08 00:15:00
"""
from alembic import op
import sqlalchemy as sa


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "biochar_farmer_profile" not in existing:
        op.create_table(
            "biochar_farmer_profile",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("farmer_code", sa.String(length=64), nullable=False),
            sa.Column("full_name_en", sa.String(length=255), nullable=False),
            sa.Column("full_name_bn", sa.String(length=255), nullable=True),
            sa.Column("guardian_name", sa.String(length=255), nullable=False),
            sa.Column("nid_sha256", sa.String(length=64), nullable=False),
            sa.Column("nid_last4", sa.String(length=4), nullable=False),
            sa.Column("phone", sa.String(length=32), nullable=True),
            sa.Column("para_village", sa.String(length=128), nullable=False),
            sa.Column("mouza", sa.String(length=128), nullable=False),
            sa.Column("upazila", sa.String(length=128), nullable=False),
            sa.Column("district", sa.String(length=64), nullable=False),
            sa.Column("payment_method", sa.String(length=32), nullable=False),
            sa.Column("payment_account_holder", sa.String(length=255), nullable=False),
            sa.Column("payment_account_masked", sa.String(length=64), nullable=False),
            sa.Column("file_check_status", sa.String(length=32), nullable=False),
            sa.Column("file_check_note", sa.Text(), nullable=True),
            sa.Column("file_checked_by", sa.String(length=128), nullable=True),
            sa.Column("file_checked_at", sa.DateTime(), nullable=True),
            sa.Column("red_flags_json", sa.Text(), nullable=True),
            sa.Column("created_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "farmer_code", name="uq_biochar_farmer_proj_code"),
        )
        op.create_index("ix_biochar_farmer_profile_organization_id", "biochar_farmer_profile", ["organization_id"], unique=False)
        op.create_index("ix_biochar_farmer_profile_project_id", "biochar_farmer_profile", ["project_id"], unique=False)
        op.create_index("ix_biochar_farmer_profile_nid_sha256", "biochar_farmer_profile", ["nid_sha256"], unique=False)
        op.create_index("ix_biochar_farmer_profile_file_check_status", "biochar_farmer_profile", ["file_check_status"], unique=False)

    if "biochar_land_parcel" not in existing:
        op.create_table(
            "biochar_land_parcel",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("farmer_id", sa.String(length=36), nullable=False),
            sa.Column("parcel_code", sa.String(length=64), nullable=False),
            sa.Column("land_category", sa.String(length=24), nullable=False),
            sa.Column("exclusion_reason", sa.Text(), nullable=True),
            sa.Column("high_risk_customary_flag", sa.Boolean(), nullable=False),
            sa.Column("basis_of_right", sa.String(length=64), nullable=False),
            sa.Column("khatian_or_deed_ref", sa.String(length=128), nullable=True),
            sa.Column("crop_type", sa.String(length=64), nullable=False),
            sa.Column("area_acres", sa.Float(), nullable=False),
            sa.Column("polygon_geojson", sa.Text(), nullable=False),
            sa.Column("headman_cert_ref", sa.String(length=128), nullable=True),
            sa.Column("circle_chief_countersigned", sa.Boolean(), nullable=False),
            sa.Column("karbari_consent_recorded", sa.Boolean(), nullable=False),
            sa.Column("counsel_or_council_confirmed", sa.Boolean(), nullable=False),
            sa.Column("no_dispute_form4_signed", sa.Boolean(), nullable=False),
            sa.Column("dispute_search_clear", sa.Boolean(), nullable=False),
            sa.Column("no_forest_clearing_form5", sa.Boolean(), nullable=False),
            sa.Column("no_other_carbon_program", sa.Boolean(), nullable=False),
            sa.Column("baseline_residue_use", sa.String(length=64), nullable=False),
            sa.Column("checklist_docs_json", sa.Text(), nullable=True),
            sa.Column("overlap_checked_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["farmer_id"], ["biochar_farmer_profile.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "parcel_code", name="uq_biochar_parcel_proj_code"),
        )
        op.create_index("ix_biochar_land_parcel_organization_id", "biochar_land_parcel", ["organization_id"], unique=False)
        op.create_index("ix_biochar_land_parcel_project_id", "biochar_land_parcel", ["project_id"], unique=False)
        op.create_index("ix_biochar_land_parcel_farmer_id", "biochar_land_parcel", ["farmer_id"], unique=False)
        op.create_index("ix_biochar_land_parcel_land_category", "biochar_land_parcel", ["land_category"], unique=False)

    if "biochar_agreement_record" not in existing:
        op.create_table(
            "biochar_agreement_record",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("farmer_id", sa.String(length=36), nullable=False),
            sa.Column("parcel_id", sa.String(length=36), nullable=False),
            sa.Column("template_version", sa.String(length=32), nullable=False),
            sa.Column("fpic_meeting_date", sa.Date(), nullable=False),
            sa.Column("fpic_language", sa.String(length=64), nullable=False),
            sa.Column("fpic_cooling_off_days", sa.Integer(), nullable=False),
            sa.Column("fpic_decision", sa.String(length=24), nullable=False),
            sa.Column("signed_date", sa.Date(), nullable=False),
            sa.Column("signing_method", sa.String(length=32), nullable=False),
            sa.Column("witness_1_name", sa.String(length=255), nullable=False),
            sa.Column("witness_2_name", sa.String(length=255), nullable=False),
            sa.Column("benefit_share_pct", sa.Float(), nullable=False),
            sa.Column("residue_floor_bdt_per_tonne", sa.Float(), nullable=False),
            sa.Column("term_years", sa.Integer(), nullable=False),
            sa.Column("no_land_transfer_clause", sa.Boolean(), nullable=False),
            sa.Column("irrevocable_carbon_rights_assigned", sa.Boolean(), nullable=False),
            sa.Column("grievance_channel_explained", sa.Boolean(), nullable=False),
            sa.Column("signed_agreement_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("agreement_sha256", sa.String(length=64), nullable=False),
            sa.Column("created_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["farmer_id"], ["biochar_farmer_profile.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["parcel_id"], ["biochar_land_parcel.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["signed_agreement_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_biochar_agreement_record_organization_id", "biochar_agreement_record", ["organization_id"], unique=False)
        op.create_index("ix_biochar_agreement_record_project_id", "biochar_agreement_record", ["project_id"], unique=False)
        op.create_index("ix_biochar_agreement_record_farmer_id", "biochar_agreement_record", ["farmer_id"], unique=False)
        op.create_index("ix_biochar_agreement_record_parcel_id", "biochar_agreement_record", ["parcel_id"], unique=False)

    if "biochar_feedstock_lot" not in existing:
        op.create_table(
            "biochar_feedstock_lot",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("farmer_id", sa.String(length=36), nullable=False),
            sa.Column("parcel_id", sa.String(length=36), nullable=False),
            sa.Column("lot_code", sa.String(length=64), nullable=False),
            sa.Column("feedstock_type", sa.String(length=64), nullable=False),
            sa.Column("delivery_date", sa.Date(), nullable=False),
            sa.Column("wet_mass_kg", sa.Float(), nullable=False),
            sa.Column("moisture_pct", sa.Float(), nullable=False),
            sa.Column("dry_mass_kg", sa.Float(), nullable=False),
            sa.Column("transport_km", sa.Float(), nullable=False),
            sa.Column("contamination_free", sa.Boolean(), nullable=False),
            sa.Column("land_use_change_free", sa.Boolean(), nullable=False),
            sa.Column("load_receipt_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["farmer_id"], ["biochar_farmer_profile.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["load_receipt_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["parcel_id"], ["biochar_land_parcel.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("project_id", "lot_code", name="uq_biochar_lot_proj_code"),
        )
        op.create_index("ix_biochar_feedstock_lot_organization_id", "biochar_feedstock_lot", ["organization_id"], unique=False)
        op.create_index("ix_biochar_feedstock_lot_project_id", "biochar_feedstock_lot", ["project_id"], unique=False)
        op.create_index("ix_biochar_feedstock_lot_period_id", "biochar_feedstock_lot", ["period_id"], unique=False)
        op.create_index("ix_biochar_feedstock_lot_farmer_id", "biochar_feedstock_lot", ["farmer_id"], unique=False)
        op.create_index("ix_biochar_feedstock_lot_parcel_id", "biochar_feedstock_lot", ["parcel_id"], unique=False)

    if "biochar_pyrolysis_batch" not in existing:
        op.create_table(
            "biochar_pyrolysis_batch",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("feedstock_lot_id", sa.String(length=36), nullable=False),
            sa.Column("batch_serial", sa.String(length=64), nullable=False),
            sa.Column("kiln_id", sa.String(length=64), nullable=False),
            sa.Column("start_ts", sa.DateTime(), nullable=False),
            sa.Column("end_ts", sa.DateTime(), nullable=False),
            sa.Column("min_temp_c", sa.Float(), nullable=False),
            sa.Column("peak_temp_c", sa.Float(), nullable=False),
            sa.Column("mean_temp_c", sa.Float(), nullable=False),
            sa.Column("residence_time_min", sa.Integer(), nullable=False),
            sa.Column("input_dry_kg", sa.Float(), nullable=False),
            sa.Column("output_biochar_dry_kg", sa.Float(), nullable=False),
            sa.Column("yield_ratio", sa.Float(), nullable=False),
            sa.Column("syngas_flared_verified", sa.Boolean(), nullable=False),
            sa.Column("aux_fuel_liters", sa.Float(), nullable=False),
            sa.Column("grid_kwh", sa.Float(), nullable=False),
            sa.Column("thermocouple_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["feedstock_lot_id"], ["biochar_feedstock_lot.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["thermocouple_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_biochar_pyrolysis_batch_organization_id", "biochar_pyrolysis_batch", ["organization_id"], unique=False)
        op.create_index("ix_biochar_pyrolysis_batch_project_id", "biochar_pyrolysis_batch", ["project_id"], unique=False)
        op.create_index("ix_biochar_pyrolysis_batch_period_id", "biochar_pyrolysis_batch", ["period_id"], unique=False)
        op.create_index("ix_biochar_pyrolysis_batch_feedstock_lot_id", "biochar_pyrolysis_batch", ["feedstock_lot_id"], unique=False)
        op.create_index("ix_biochar_pyrolysis_batch_batch_serial", "biochar_pyrolysis_batch", ["batch_serial"], unique=True)

    if "biochar_lab_certificate" not in existing:
        op.create_table(
            "biochar_lab_certificate",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("batch_id", sa.String(length=36), nullable=False),
            sa.Column("lab_name", sa.String(length=255), nullable=False),
            sa.Column("iso_17025_accred_no", sa.String(length=128), nullable=False),
            sa.Column("sample_qr_code", sa.String(length=64), nullable=False),
            sa.Column("analysis_date", sa.Date(), nullable=False),
            sa.Column("organic_carbon_pct", sa.Float(), nullable=False),
            sa.Column("h_c_org_molar_ratio", sa.Float(), nullable=False),
            sa.Column("o_c_org_molar_ratio", sa.Float(), nullable=True),
            sa.Column("ash_pct", sa.Float(), nullable=True),
            sa.Column("ph", sa.Float(), nullable=True),
            sa.Column("ec_ds_m", sa.Float(), nullable=True),
            sa.Column("moisture_pct", sa.Float(), nullable=False),
            sa.Column("heavy_metals_pass", sa.Boolean(), nullable=False),
            sa.Column("pah_pass", sa.Boolean(), nullable=False),
            sa.Column("cert_artifact_id", sa.String(length=36), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["batch_id"], ["biochar_pyrolysis_batch.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["cert_artifact_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_biochar_lab_certificate_organization_id", "biochar_lab_certificate", ["organization_id"], unique=False)
        op.create_index("ix_biochar_lab_certificate_project_id", "biochar_lab_certificate", ["project_id"], unique=False)
        op.create_index("ix_biochar_lab_certificate_batch_id", "biochar_lab_certificate", ["batch_id"], unique=False)

    if "biochar_soil_application" not in existing:
        op.create_table(
            "biochar_soil_application",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("organization_id", sa.String(length=64), nullable=False),
            sa.Column("project_id", sa.String(length=36), nullable=False),
            sa.Column("period_id", sa.String(length=36), nullable=True),
            sa.Column("batch_id", sa.String(length=36), nullable=False),
            sa.Column("parcel_id", sa.String(length=36), nullable=False),
            sa.Column("applied_mass_dry_kg", sa.Float(), nullable=False),
            sa.Column("application_rate_t_ha", sa.Float(), nullable=False),
            sa.Column("soil_temp_c", sa.Float(), nullable=False),
            sa.Column("applied_at", sa.DateTime(), nullable=False),
            sa.Column("gps_lat", sa.Float(), nullable=False),
            sa.Column("gps_lng", sa.Float(), nullable=False),
            sa.Column("before_photo_id", sa.String(length=36), nullable=True),
            sa.Column("mixing_photo_id", sa.String(length=36), nullable=True),
            sa.Column("after_photo_id", sa.String(length=36), nullable=True),
            sa.Column("recipient_consent_id", sa.String(length=36), nullable=True),
            sa.Column("recorded_by", sa.String(length=128), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["after_photo_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["batch_id"], ["biochar_pyrolysis_batch.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["before_photo_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["mixing_photo_id"], ["dmrv_evidence_artifact.id"]),
            sa.ForeignKeyConstraint(["parcel_id"], ["biochar_land_parcel.id"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["period_id"], ["dmrv_monitoring_period.id"], ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["project_id"], ["dmrv_project.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["recipient_consent_id"], ["dmrv_evidence_artifact.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_biochar_soil_application_organization_id", "biochar_soil_application", ["organization_id"], unique=False)
        op.create_index("ix_biochar_soil_application_project_id", "biochar_soil_application", ["project_id"], unique=False)
        op.create_index("ix_biochar_soil_application_period_id", "biochar_soil_application", ["period_id"], unique=False)
        op.create_index("ix_biochar_soil_application_batch_id", "biochar_soil_application", ["batch_id"], unique=False)
        op.create_index("ix_biochar_soil_application_parcel_id", "biochar_soil_application", ["parcel_id"], unique=False)


def downgrade():
    for tbl in (
        "biochar_soil_application",
        "biochar_lab_certificate",
        "biochar_pyrolysis_batch",
        "biochar_feedstock_lot",
        "biochar_agreement_record",
        "biochar_land_parcel",
        "biochar_farmer_profile",
    ):
        op.drop_table(tbl)
