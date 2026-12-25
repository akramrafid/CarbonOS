"""Solar readings: the time as it was sent, and no two intervals of one meter that share a moment

Two empty columns and a trigger for new writes. No old row is changed: rows whose zone was dropped keep reported_start NULL,
and scripts/inspect_old_readings.py lists the ones a person should look at.

Revision ID: 0008
Revises: 0007
"""
import sqlalchemy as sa
from alembic import op

from carbon_monitoring.solar_models import overlap_guard_ddl

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TABLE = "solar_generation_interval"


def upgrade():
    bind = op.get_bind()
    present = {c["name"] for c in sa.inspect(bind).get_columns(TABLE)}  # 0001 builds from current models
    for name in ("reported_start", "reported_end"):
        if name not in present:
            op.add_column(TABLE, sa.Column(name, sa.String(40), nullable=True))
    for sql in overlap_guard_ddl(bind.dialect.name):
        bind.exec_driver_sql(sql)


def downgrade():
    bind = op.get_bind()
    if bind.execute(sa.text(f"SELECT count(*) FROM {TABLE} WHERE reported_start IS NOT NULL")).scalar():
        raise RuntimeError("Readings carry the time as it was sent; the schema before 0008 cannot hold it")
    if bind.dialect.name == "sqlite":
        for e in ("insert", "update"):
            op.execute(f"DROP TRIGGER IF EXISTS trg_solar_interval_overlap_{e}")
    else:
        op.execute(f"DROP TRIGGER IF EXISTS trg_solar_interval_overlap ON {TABLE}")
        op.execute("DROP FUNCTION IF EXISTS solar_interval_no_overlap()")
    for name in ("reported_start", "reported_end"):
        op.drop_column(TABLE, name)
