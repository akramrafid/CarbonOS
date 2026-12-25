"""The statement that a meter is a separate connection, and the time zone of a facility

Two empty columns. No value, total or hash of an existing record changes; what was never stated stays unstated (NULL).
Refuses to downgrade while somebody has used one of them: the older schema cannot hold the statement.

Revision ID: 0023
Revises: 0022
"""
import sqlalchemy as sa
from alembic import op

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None

COLUMNS = (('esg_activity_record', 'separate_supply', sa.Boolean()), ('esg_facility', 'time_zone', sa.String(40)))


def upgrade():
    for table, name, kind in COLUMNS:
        op.add_column(table, sa.Column(name, kind))


def downgrade():
    for table, name, _ in COLUMNS:
        rows = op.get_bind().execute(sa.text(f'SELECT count(*) FROM {table} WHERE {name} IS NOT NULL')).scalar()
        if rows:
            raise RuntimeError(f'{rows} row(s) in {table} use {name}; the schema before 0023 cannot hold it')
    for table, name, _ in COLUMNS:
        op.drop_column(table, name)
