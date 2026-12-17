"""inadimplencia por unidade (sem nomes)

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inadimplencia",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("unidade", sa.String(length=20), nullable=False),
        sa.Column("competencia", sa.String(length=7), nullable=False),
        sa.Column("valor", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("ref_data", sa.Date(), nullable=False),
        sa.Column("vencimento", sa.Date(), nullable=False),
        sa.Column("dias_atraso", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("unidade", "competencia", "ref_data"),
    )


def downgrade() -> None:
    op.drop_table("inadimplencia")
