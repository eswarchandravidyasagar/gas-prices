from fastapi import APIRouter, Depends, HTTPException, Query
from geoalchemy2 import Geometry
from geoalchemy2.elements import WKTElement
from geoalchemy2.functions import ST_Distance, ST_DWithin, ST_X, ST_Y
from sqlalchemy import cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.freshness import age_hours, classify_freshness, millis_to_price
from app.models import FuelType as FuelTypeModel
from app.models import PriceReport, Station
from app.schemas import (
    Currency,
    Freshness,
    FuelType,
    PriceReportOut,
    PriceUnit,
    StationDetail,
    StationNearby,
)

router = APIRouter(prefix="/stations", tags=["stations"])


def sort_nearby_results(results: list[StationNearby]) -> list[StationNearby]:
    priced = [result for result in results if result.price is not None]
    market_contexts = {(result.currency, result.unit) for result in priced}
    if len(market_contexts) > 1:
        return sorted(results, key=lambda result: result.distance_km)
    unpriced = [result for result in results if result.price is None]
    priced.sort(
        key=lambda result: (
            result.price if result.price is not None else float("inf"),
            result.distance_km,
        )
    )
    unpriced.sort(key=lambda result: result.distance_km)
    return priced + unpriced


def _report_out(report: PriceReport) -> PriceReportOut:
    return PriceReportOut(
        id=report.id,
        fuel_type=FuelType(report.fuel_type.value),
        price=millis_to_price(report.price_millis_per_unit),
        observed_at=report.observed_at,
        source=report.source.value,
        currency=Currency(report.currency),
        unit=PriceUnit(report.unit),
        freshness=classify_freshness(report.observed_at),
        age_hours=round(age_hours(report.observed_at), 2),
    )


@router.get("/nearby", response_model=list[StationNearby])
async def nearby_stations(
    lat: float = Query(..., ge=18, le=84),
    lon: float = Query(..., ge=-180, le=-50),
    radius_km: float = Query(10, ge=0.5, le=100),
    limit: int = Query(1000, ge=1, le=2000),
    fuel: FuelType = Query(FuelType.regular),
    include_stale: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    point = WKTElement(f"POINT({lon} {lat})", srid=4326)
    radius_m = radius_km * 1000
    fuel_model = FuelTypeModel(fuel.value)
    geom = cast(Station.location, Geometry)
    dist = ST_Distance(Station.location, point)

    stmt = (
        select(
            Station,
            dist.label("distance_m"),
            ST_Y(geom).label("lat"),
            ST_X(geom).label("lon"),
        )
        .where(Station.is_active.is_(True), ST_DWithin(Station.location, point, radius_m))
        .order_by(dist)
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    if not rows:
        return []

    station_ids = [station.id for station, _, _, _ in rows]
    price_stmt = (
        select(PriceReport)
        .where(
            PriceReport.station_id.in_(station_ids),
            PriceReport.fuel_type == fuel_model,
        )
        .distinct(PriceReport.station_id)
        .order_by(
            PriceReport.station_id,
            PriceReport.observed_at.desc(),
            PriceReport.id.desc(),
        )
    )
    reports = {
        r.station_id: r for r in (await db.execute(price_stmt)).scalars().all()
    }

    results: list[StationNearby] = []
    for station, distance_m, lat_s, lon_s in rows:
        report = reports.get(station.id)
        freshness = None
        age = None
        price = None
        observed_at = None
        fuel_out = None
        currency = None
        unit = None
        if report is not None:
            freshness = classify_freshness(report.observed_at)
            if freshness == Freshness.hidden or (freshness == Freshness.soft_stale and not include_stale):
                report = None
            else:
                price = millis_to_price(report.price_millis_per_unit)
                observed_at = report.observed_at
                fuel_out = fuel
                currency = Currency(report.currency)
                unit = PriceUnit(report.unit)
                age = round(age_hours(report.observed_at), 2)

        results.append(
            StationNearby(
                id=station.id,
                osm_id=station.osm_id,
                name=station.name,
                brand=station.brand,
                city=station.city,
                region=station.region,
                country_code=station.country_code,
                address=station.address,
                lat=float(lat_s),
                lon=float(lon_s),
                distance_km=round(float(distance_m) / 1000, 2),
                price=price,
                fuel_type=fuel_out,
                observed_at=observed_at,
                currency=currency,
                unit=unit,
                freshness=freshness if report is not None else None,
                age_hours=age,
            )
        )

    return sort_nearby_results(results)


@router.get("/{station_id}", response_model=StationDetail)
async def station_detail(station_id: int, db: AsyncSession = Depends(get_db)):
    geom = cast(Station.location, Geometry)
    stmt = select(Station, ST_Y(geom).label("lat"), ST_X(geom).label("lon")).where(Station.id == station_id)
    row = (await db.execute(stmt)).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Station not found")
    station, lat_s, lon_s = row

    reports_stmt = (
        select(PriceReport)
        .where(PriceReport.station_id == station_id)
        .order_by(PriceReport.observed_at.desc())
        .limit(50)
    )
    reports = list((await db.execute(reports_stmt)).scalars())

    latest_by_fuel: dict[str, PriceReport] = {}
    for report in reports:
        key = report.fuel_type.value
        if key not in latest_by_fuel and classify_freshness(report.observed_at) != Freshness.hidden:
            latest_by_fuel[key] = report

    return StationDetail(
        id=station.id,
        osm_id=station.osm_id,
        name=station.name,
        brand=station.brand,
        city=station.city,
        region=station.region,
        country_code=station.country_code,
        address=station.address,
        lat=float(lat_s),
        lon=float(lon_s),
        latest_prices=[_report_out(r) for r in latest_by_fuel.values()],
        recent_reports=[_report_out(r) for r in reports if classify_freshness(r.observed_at) != Freshness.hidden],
    )