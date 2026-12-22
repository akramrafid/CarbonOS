"""baseline data origin; credit volumes and confidence are no longer written

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-23

Baselines record whether their comparison plots were simulated or measured; rows that exist already are 'unknown'.
The withdrawn credit columns become nullable so new rows can leave them empty. Values stored before stay in the
database (they are part of signed provenance records) but no endpoint returns them.
"""
import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

BASELINE = "carbon_mrv_baselineassessment"
WITHDRAWN = ("gross_additionality_tco2e", "buffer_withheld_tco2e", "net_creditable_tco2e")


def upgrade():
    insp = sa.inspect(op.get_bind())
    has_origin = "data_origin" in {c["name"] for c in insp.get_columns(BASELINE)}  # 0001 builds from current models
    with op.batch_alter_table(BASELINE) as b:
        if not has_origin:
            b.add_column(sa.Column("data_origin", sa.String(32), nullable=False, server_default="unknown"))
        for c in WITHDRAWN:
            b.alter_column(c, existing_type=sa.Float(), nullable=True)
    with op.batch_alter_table("farmers_ai_carbonresult") as b:
        b.alter_column("confidence", existing_type=sa.Float(), nullable=True)


def downgrade():
    # The columns stay nullable: rows written since have no value, and inventing one would be a false figure.
    with op.batch_alter_table(BASELINE) as b:
        b.drop_column("data_origin")
