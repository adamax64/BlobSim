"""rename actions to contender_data and store event states and traits

Revision ID: n9o0p1q2r3s4
Revises: m8n9o0p1q2r3
Create Date: 2026-12-28 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "n9o0p1q2r3s4"
down_revision: Union[str, None] = "m8n9o0p1q2r3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table("actions", "contender_data", schema="BCS")
    op.execute(
        'ALTER SEQUENCE "BCS".actions_tmp_id_seq RENAME TO contender_data_id_seq'
    )
    op.add_column(
        "contender_data",
        sa.Column("states", sa.JSON(), nullable=True),
        schema="BCS",
    )
    op.add_column(
        "contender_data",
        sa.Column("traits", sa.JSON(), nullable=True),
        schema="BCS",
    )


def downgrade() -> None:
    op.drop_column("contender_data", "traits", schema="BCS")
    op.drop_column("contender_data", "states", schema="BCS")
    op.execute(
        'ALTER SEQUENCE "BCS".contender_data_id_seq RENAME TO actions_tmp_id_seq'
    )
    op.rename_table("contender_data", "actions", schema="BCS")
