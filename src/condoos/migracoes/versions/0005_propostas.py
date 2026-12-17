"""propostas: sugestões que só valem depois de aprovadas

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "propostas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("alvo", sa.String(length=40), nullable=True),
        sa.Column("detalhes", sa.Text(), nullable=True),
        sa.Column("risco", sa.String(length=10), nullable=False),
        sa.Column("retorno", sa.String(length=10), nullable=False),
        sa.Column("origem", sa.String(length=10), nullable=False),
        sa.Column("estado", sa.String(length=12), nullable=False),
        sa.Column("criada_em", sa.DateTime(), nullable=False),
        sa.Column("decidida_em", sa.DateTime(), nullable=True),
        sa.Column("decidida_por", sa.String(length=80), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("propostas")
