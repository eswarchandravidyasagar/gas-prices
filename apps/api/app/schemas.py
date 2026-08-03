from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class FuelType(str, Enum):
    regular = "regular"
    midgrade = "midgrade"
    premium = "premium"
    diesel = "diesel"


class Freshness(str, Enum):
    fresh = "fresh"
    soft_stale = "soft_stale"
    hidden = "hidden"


class Currency(str, Enum):
    CAD = "CAD"
    USD = "USD"


class PriceUnit(str, Enum):
    litre = "litre"
    gallon = "gallon"


class PriceSubmit(BaseModel):
    station_id: int
    fuel_type: FuelType = FuelType.regular
    price: float = Field(..., gt=0.1, lt=15.0)
    currency: Currency = Currency.CAD
    unit: PriceUnit = PriceUnit.litre


class PriceReportOut(BaseModel):
    id: int
    fuel_type: FuelType
    price: float
    observed_at: datetime
    source: str
    currency: Currency
    unit: PriceUnit
    freshness: Freshness
    age_hours: float

    model_config = {"from_attributes": True}


class StationNearby(BaseModel):
    id: int
    osm_id: int
    name: str
    brand: str | None
    city: str | None
    region: str | None
    country_code: str | None
    address: str | None
    lat: float
    lon: float
    distance_km: float
    price: float | None
    fuel_type: FuelType | None
    observed_at: datetime | None
    currency: Currency | None
    unit: PriceUnit | None
    freshness: Freshness | None
    age_hours: float | None


class StationDetail(BaseModel):
    id: int
    osm_id: int
    name: str
    brand: str | None
    city: str | None
    region: str | None
    country_code: str | None
    address: str | None
    lat: float
    lon: float
    latest_prices: list[PriceReportOut]
    recent_reports: list[PriceReportOut]


class RegionalAverageOut(BaseModel):
    region: str
    fuel_type: FuelType
    price: float
    as_of: datetime
    source: str
    note: str | None = None


class SyncResult(BaseModel):
    upserted: int
    message: str


class HealthOut(BaseModel):
    status: str
    service: str