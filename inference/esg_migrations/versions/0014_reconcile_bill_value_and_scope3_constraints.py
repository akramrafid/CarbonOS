"""reconcile esg_bill_value entered-status constraints and esg_scope3_record enum checks

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-08 18:25:00

Forward-only reconciliation of PostgreSQL/Alembic check constraints against ledger_models.py:
- esg_bill_value.ck_esg_bill_value_status: adds 'entered' (introduced by manual gap-fill entry in bill_service.enter_value)
- esg_bill_value.ck_esg_bill_value_reviewer: requires confirmed_by when status = 'entered' as well as confirmed/corrected/rejected
- esg_scope3_record: enforces category, calculation_method, and status enum checks matching ledger_models.py

Historical migrations 0007 and 0012 are left untouched so existing databases upgrade cleanly from 0013 -> 0014.
"""
from alembic import op


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None

_OLD_BILL_VALUE_STATUS_CK = (
    "status IN ('extracted','confirmed','corrected','rejected','unmapped','derived','superseded')"
)
_NEW_BILL_VALUE_STATUS_CK = (
    "status IN ('extracted','confirmed','corrected','entered','rejected','unmapped','derived','superseded')"
)

_OLD_BILL_VALUE_REVIEWER_CK = (
    "status NOT IN ('confirmed','corrected','rejected') OR confirmed_by IS NOT NULL"
)
_NEW_BILL_VALUE_REVIEWER_CK = (
    "status NOT IN ('confirmed','corrected','entered','rejected') OR confirmed_by IS NOT NULL"
)

_SCOPE3_CONSTRAINTS = (
    (
        'ck_esg_scope3_category',
        "category IN ("
        "'cat_1_purchased_goods','cat_2_capital_goods','cat_3_fuel_energy_related',"
        "'cat_4_upstream_transport','cat_5_waste_generated','cat_6_business_travel',"
        "'cat_7_employee_commuting','cat_8_upstream_leased_assets','cat_9_downstream_transport',"
        "'cat_10_processing_sold_products','cat_11_use_sold_products','cat_12_eol_sold_products',"
        "'cat_13_downstream_leased_assets','cat_14_franchises','cat_15_investments')",
    ),
    (
        'ck_esg_scope3_method',
        "calculation_method IN ('supplier_specific','hybrid','average_data','spend_based')",
    ),
    (
        'ck_esg_scope3_status',
        "status IN ('DRAFT','SUBMITTED','APPROVED','REJECTED','SUPERSEDED')",
    ),
)


def upgrade():
    with op.batch_alter_table('esg_bill_value') as batch_op:
        batch_op.drop_constraint('ck_esg_bill_value_status', type_='check')
        batch_op.create_check_constraint('ck_esg_bill_value_status', _NEW_BILL_VALUE_STATUS_CK)
        batch_op.drop_constraint('ck_esg_bill_value_reviewer', type_='check')
        batch_op.create_check_constraint('ck_esg_bill_value_reviewer', _NEW_BILL_VALUE_REVIEWER_CK)

    with op.batch_alter_table('esg_scope3_record') as batch_op:
        for name, condition in _SCOPE3_CONSTRAINTS:
            batch_op.create_check_constraint(name, condition)


def downgrade():
    with op.batch_alter_table('esg_scope3_record') as batch_op:
        for name, _ in reversed(_SCOPE3_CONSTRAINTS):
            batch_op.drop_constraint(name, type_='check')

    with op.batch_alter_table('esg_bill_value') as batch_op:
        batch_op.drop_constraint('ck_esg_bill_value_reviewer', type_='check')
        batch_op.create_check_constraint('ck_esg_bill_value_reviewer', _OLD_BILL_VALUE_REVIEWER_CK)
        batch_op.drop_constraint('ck_esg_bill_value_status', type_='check')
        batch_op.create_check_constraint('ck_esg_bill_value_status', _OLD_BILL_VALUE_STATUS_CK)
