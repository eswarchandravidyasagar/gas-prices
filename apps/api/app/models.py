import enum
from datetime import datetime

from geoalchemy2 import Geography
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FuelType(str, enum.Enum):
    regular = "regular"
    midgrade = "midgrade"
    premium = "premium"
    diesel = "diesel"


class PriceSource(str, enum.Enum):
    user = "user"
    manual = "manual"
    nrcan = "nrcan"


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    osm_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), default="Gas Station")
    brand: Mapped[str | None] = mapped_column(String(128), nullable=True)
    city: Mapped[str | None] = mapped_column(String(128), nullable=True)
    region: Mapped[str | None] = mapped_column(String(128), nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="osm")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    source_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    location = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    price_reports: Mapped[list["PriceReport"]] = relationship(back_populates="station")

    __table_args__ = (
        Index("ix_stations_location", "location", postgresql_using="gist"),
        Index("ix_stations_country_region", "country_code", "region"),
        Index("ix_stations_active", "is_active"),
    )


class PriceReport(Base):
    __tablename__ = "price_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id", ondelete="CASCADE"), index=True)
    fuel_type: Mapped[FuelType] = mapped_column(Enum(FuelType, name="fuel_type"), index=True)
    price_millis_per_unit: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="CAD")
    unit: Mapped[str] = mapped_column(String(8), default="litre")
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    source: Mapped[PriceSource] = mapped_column(Enum(PriceSource, name="price_source"), default=PriceSource.user)
    reporter_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    station: Mapped["Station"] = relationship(back_populates="price_reports")

    __table_args__ = (
        Index("ix_price_reports_station_fuel_observed", "station_id", "fuel_type", "observed_at"),
    )


class RegionalAverage(Base):
    __tablename__ = "regional_averages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    region: Mapped[str] = mapped_column(String(64), index=True)
    fuel_type: Mapped[FuelType] = mapped_column(Enum(FuelType, name="fuel_type", create_type=False))
    price_millis_per_unit: Mapped[int] = mapped_column(Integer)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source: Mapped[str] = mapped_column(String(32), default="nrcan")
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (UniqueConstraint("region", "fuel_type", name="uq_regional_averages_region_fuel"),)


class RateLimitBucket(Base):
    __tablename__ = "rate_limit_buckets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))