"""store prices as thousandths per reported unit

Revision ID: 003
Revises: 002
Create Date: 2026-08-03
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "price_reports",
        sa.Column("price_millis_per_unit", sa.Integer(), nullable=True),
    )
    op.execute(
        "UPDATE price_reports "
        "SET price_millis_per_unit = price_cents_per_litre * 10"
    )
    op.alter_column("price_reports", "price_millis_per_unit", nullable=False)
    op.drop_column("price_reports", "price_cents_per_litre")

    op.add_column(
        "regional_averages",
        sa.Column("price_millis_per_unit", sa.Integer(), nullable=True),
    )
    op.execute(
        "UPDATE regional_averages "
        "SET price_millis_per_unit = price_cents_per_litre * 10"
    )
    op.alter_column("regional_averages", "price_millis_per_unit", nullable=False)
    op.drop_column("regional_averages", "price_cents_per_litre")


def downgrade() -> None:
    op.add_column(
        "regional_averages",
        sa.Column("price_cents_per_litre", sa.Integer(), nullable=True),
    )
    op.execute(
        "UPDATE regional_averages "
        "SET price_cents_per_litre = ROUND(price_millis_per_unit / 10.0)"
    )
    op.alter_column("regional_averages", "price_cents_per_litre", nullable=False)
    op.drop_column("regional_averages", "price_millis_per_unit")

    op.add_column(
        "price_reports",
        sa.Column("price_cents_per_litre", sa.Integer(), nullable=True),
    )
    op.execute(
        "UPDATE price_reports "
        "SET price_cents_per_litre = ROUND(price_millis_per_unit / 10.0)"
    )
    op.alter_column("price_reports", "price_cents_per_litre", nullable=False)
    op.drop_column("price_reports", "price_millis_per_unit")
