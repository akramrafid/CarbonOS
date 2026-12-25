"""Indexes for the columns that point to ledger records, factors and messages

When a record is removed, the database looks for rows that point to it. Without an index it read the whole table for each record, so
removing an expired demonstration workspace took 13 seconds in a database with 80,000 calculation lines, and each new visitor waited
for that. Only indexes are added: no value, total or hash is changed. On a database in use, build them CONCURRENTLY beforehand.

Revision ID: 0025
Revises: 0024
"""
from alembic import op

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None

INDEXES = [(f'ix_{table}_{column}', table, [column]) for table, column in (
    ('esg_activity_record', 'factor_id'), ('esg_activity_record', 'market_factor_id'), ('esg_activity_record', 'supersedes_id'),
    ('esg_calculation_line', 'activity_id'), ('esg_calculation_line', 'factor_id'), ('esg_bill_value', 'activity_id'))]
INDEXES.append(('ix_esg_reading_batch', 'esg_reading', ['organization_id', 'batch_id']))


def upgrade():
    for name, table, columns in INDEXES:
        op.create_index(name, table, columns)


def downgrade():
    for name, table, _ in reversed(INDEXES):
        op.drop_index(name, table_name=table)
