"""Row-level security on every tenant table (PostgreSQL)

No data changes. SQLite has no row-level security, so there this revision does nothing. See esg_rag/tenancy.py for the
policies and docs/carbonos-v4/p02/07_DATABASE_SECURITY_AND_RLS.md for the roles and the rollback.

Revision ID: 0017
Revises: 0016
"""
import sqlalchemy as sa
from alembic import op

from esg_rag import tenancy

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None

LATER = ('esg_evidence_document', 'esg_climate_forecast', 'esg_climate_alert', 'esg_decarb_scenario', 'esg_decarb_review',  # 0018 to 0027
         'esg_compliance_record', 'esg_compliance_review', 'esg_supplier_link', 'esg_supplier_request', 'esg_supplier_submission',
         'esg_supplier_decision', 'esg_supplier_share', 'esg_supplier_proposal', 'esg_geo_record', 'esg_geo_review',
         'esg_device', 'esg_meter_point', 'esg_meter_setting', 'esg_meter_event', 'esg_device_key', 'esg_calibration', 'esg_reading_batch',
         'esg_reading', 'esg_incident', 'esg_facility_assignment', 'esg_meter_watch', 'esg_meter_watch_run', 'esg_notice', 'esg_retention_policy', 'esg_archive',
         'esg_carbon_project', 'esg_carbon_record', 'esg_carbon_event', 'esg_carbon_lot', 'esg_carbon_entry', 'esg_carbon_grant', 'esg_carbon_opinion')
TABLES = [t for t in tenancy.PROTECTED if t not in LATER]


def _run(statements):
    for sql in statements:
        op.execute(sa.text(sql.replace(':', '\\:')))


def upgrade():
    if op.get_bind().dialect.name == 'postgresql':
        _run(tenancy.policy_ddl(TABLES))


def downgrade():
    if op.get_bind().dialect.name == 'postgresql':
        _run(tenancy.drop_policy_ddl(TABLES))
