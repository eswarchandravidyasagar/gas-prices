"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-08-03

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geography

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    fuel_type = sa.Enum("regular", "midgrade", "premium", "diesel", name="fuel_type")
    price_source = sa.Enum("user", "manual", "nrcan", name="price_source")

    op.create_table(
        "stations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("osm_id", sa.BigInteger(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("brand", sa.String(length=128), nullable=True),
        sa.Column("city", sa.String(length=128), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("location", Geography(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("osm_id"),
    )
    op.create_index("ix_stations_osm_id", "stations", ["osm_id"])
    op.create_index("ix_stations_location", "stations", ["location"], postgresql_using="gist")

    op.create_table(
        "price_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("station_id", sa.Integer(), nullable=False),
        sa.Column("fuel_type", fuel_type, nullable=False),
        sa.Column("price_cents_per_litre", sa.Integer(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("source", price_source, nullable=False),
        sa.Column("reporter_hash", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(["station_id"], ["stations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_price_reports_station_id", "price_reports", ["station_id"])
    op.create_index("ix_price_reports_fuel_type", "price_reports", ["fuel_type"])
    op.create_index("ix_price_reports_observed_at", "price_reports", ["observed_at"])
    op.create_index(
        "ix_price_reports_station_fuel_observed",
        "price_reports",
        ["station_id", "fuel_type", "observed_at"],
    )

    op.create_table(
        "regional_averages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("region", sa.String(length=64), nullable=False),
        sa.Column("fuel_type", fuel_type, nullable=False),
        sa.Column("price_cents_per_litre", sa.Integer(), nullable=False),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("region", "fuel_type", name="uq_regional_averages_region_fuel"),
    )
    op.create_index("ix_regional_averages_region", "regional_averages", ["region"])

    op.create_table(
        "rate_limit_buckets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key"),
    )
    op.create_index("ix_rate_limit_buckets_key", "rate_limit_buckets", ["key"])


def downgrade() -> None:
    op.drop_table("rate_limit_buckets")
    op.drop_table("regional_averages")
    op.drop_table("price_reports")
    op.drop_table("stations")
    sa.Enum(name="price_source").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="fuel_type").drop(op.get_bind(), checkfirst=True)