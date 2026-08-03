from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.freshness import millis_to_price
from app.models import FuelType as FuelTypeModel
from app.models import RegionalAverage
from app.schemas import FuelType, RegionalAverageOut

router = APIRouter(prefix="/averages", tags=["averages"])

# Seeded Ontario-context averages (NRCan-style). Update via seed or admin later.
DEFAULT_AVERAGES = [
    (FuelType.regular, 1550, "Ontario weekly average context (seed)"),
    (FuelType.midgrade, 1750, "Ontario weekly average context (seed)"),
    (FuelType.premium, 1850, "Ontario weekly average context (seed)"),
    (FuelType.diesel, 1650, "Ontario weekly average context (seed)"),
]


async def ensure_ontario_averages(db: AsyncSession) -> None:
    for fuel, millis, note in DEFAULT_AVERAGES:
        existing = (
            await db.execute(
                select(RegionalAverage).where(
                    RegionalAverage.region == "ontario",
                    RegionalAverage.fuel_type == FuelTypeModel(fuel.value),
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                RegionalAverage(
                    region="ontario",
                    fuel_type=FuelTypeModel(fuel.value),
                    price_millis_per_unit=millis,
                    as_of=datetime.now(timezone.utc),
                    source="nrcan",
                    note=note,
                )
            )
    await db.commit()


@router.get("/ontario", response_model=list[RegionalAverageOut])
async def ontario_averages(db: AsyncSession = Depends(get_db)):
    await ensure_ontario_averages(db)
    rows = (
        await db.execute(select(RegionalAverage).where(RegionalAverage.region == "ontario"))
    ).scalars().all()
    return [
        RegionalAverageOut(
            region=r.region,
            fuel_type=FuelType(r.fuel_type.value),
            price=millis_to_price(r.price_millis_per_unit),
            as_of=r.as_of,
            source=r.source,
            note=r.note,
        )
        for r in rows
    ]