from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.freshness import age_hours, classify_freshness, millis_to_price, price_to_millis
from app.market import market_context
from app.models import FuelType as FuelTypeModel
from app.models import PriceReport, PriceSource, Station
from app.rate_limit import check_and_increment, client_key
from app.schemas import FuelType, PriceReportOut, PriceSubmit

router = APIRouter(prefix="/prices", tags=["prices"])


@router.post("", response_model=PriceReportOut, status_code=201)
async def submit_price(
    body: PriceSubmit,
    request: Request,
    db: AsyncSession = Depends(get_db),
    x_client_fingerprint: str | None = Header(default=None),
):
    station = await db.get(Station, body.station_id)
    if station is None:
        raise HTTPException(status_code=404, detail="Station not found")
    expected_market = market_context(station.country_code)
    if expected_market is None:
        raise HTTPException(status_code=400, detail="Station country is not supported")
    if (body.currency.value, body.unit.value) != expected_market:
        currency, unit = expected_market
        raise HTTPException(
            status_code=400,
            detail=f"Prices for this station must use {currency} per {unit}",
        )

    key = client_key(request, x_client_fingerprint)
    await check_and_increment(db, key)

    report = PriceReport(
        station_id=body.station_id,
        fuel_type=FuelTypeModel(body.fuel_type.value),
        price_millis_per_unit=price_to_millis(body.price),
        observed_at=datetime.now(timezone.utc),
        source=PriceSource.user,
        currency=body.currency.value,
        unit=body.unit.value,
        reporter_hash=key[:32],
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)

    return PriceReportOut(
        id=report.id,
        fuel_type=FuelType(report.fuel_type.value),
        price=millis_to_price(report.price_millis_per_unit),
        observed_at=report.observed_at,
        source=report.source.value,
        currency=report.currency,
        unit=report.unit,
        freshness=classify_freshness(report.observed_at),
        age_hours=round(age_hours(report.observed_at), 2),
    )