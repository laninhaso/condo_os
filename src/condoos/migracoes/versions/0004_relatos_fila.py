"""relatos viram a fila do Telegram: id da atualização (único por canal) e erro

Revision ID: 0004
Revises: 0003
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("relatos") as b:
        b.add_column(sa.Column("update_id", sa.Integer(), nullable=True))
        b.add_column(sa.Column("erro", sa.Text(), nullable=True))
        b.create_unique_constraint("uq_relatos_canal_update", ["canal", "update_id"])


def downgrade() -> None:
    with op.batch_alter_table("relatos") as b:
        b.drop_constraint("uq_relatos_canal_update", type_="unique")
        b.drop_column("erro")
        b.drop_column("update_id")
