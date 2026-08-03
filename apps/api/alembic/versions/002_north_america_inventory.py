"""north america station inventory metadata

Revision ID: 002
Revises: 001
Create Date: 2026-08-03
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("stations", sa.Column("region", sa.String(length=128), nullable=True))
    op.add_column("stations", sa.Column("country_code", sa.String(length=2), nullable=True))
    op.add_column(
        "stations",
        sa.Column("source", sa.String(length=32), server_default="osm", nullable=False),
    )
    op.add_column(
        "stations",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )
    op.add_column(
        "stations",
        sa.Column(
            "source_updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_stations_country_region",
        "stations",
        ["country_code", "region"],
    )
    op.create_index("ix_stations_active", "stations", ["is_active"])

    op.add_column(
        "price_reports",
        sa.Column("currency", sa.String(length=3), server_default="CAD", nullable=False),
    )
    op.add_column(
        "price_reports",
        sa.Column("unit", sa.String(length=8), server_default="litre", nullable=False),
    )

    # The existing launch inventory is KWCG, Ontario.
    op.execute(
        "UPDATE stations SET country_code = 'CA', region = COALESCE(region, 'ON') "
        "WHERE country_code IS NULL"
    )


def downgrade() -> None:
    op.drop_column("price_reports", "unit")
    op.drop_column("price_reports", "currency")
    op.drop_index("ix_stations_active", table_name="stations")
    op.drop_index("ix_stations_country_region", table_name="stations")
    op.drop_column("stations", "source_updated_at")
    op.drop_column("stations", "is_active")
    op.drop_column("stations", "source")
    op.drop_column("stations", "country_code")
    op.drop_column("stations", "region")
