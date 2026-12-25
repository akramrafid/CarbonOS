"""the buffer of a forest stratum is stated or empty, never assumed

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-25

The program used 18 % when nobody stated a buffer. No rule gives that figure. Stored rows keep their value, because it cannot be
told afterwards whether somebody typed it. New rows without a statement stay empty.
"""
import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("forestry_stratum") as b:
        b.alter_column("buffer_pool_pct", existing_type=sa.Float(), nullable=True, server_default=None)


def downgrade():
    # The column stays nullable: a row without a statement has no value, and inventing one would be a false figure.
    pass
