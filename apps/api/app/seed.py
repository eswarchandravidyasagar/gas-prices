"""Seed demo prices after OSM sync. Run: python -m app.seed"""

import asyncio
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.database import SessionLocal
from app.freshness import price_to_millis
from app.models import FuelType, PriceReport, PriceSource, Station
from app.osm_sync import sync_stations
from app.routers.averages import ensure_ontario_averages


async def main():
    async with SessionLocal() as db:
        count = (await db.execute(select(func.count()).select_from(Station))).scalar_one()
        if count == 0:
            print("Syncing stations from OpenStreetMap…")
            upserted = await sync_stations(db)
            print(f"Upserted {upserted} stations")
        else:
            print(f"Stations already present: {count}")

        await ensure_ontario_averages(db)

        existing_reports = (await db.execute(select(func.count()).select_from(PriceReport))).scalar_one()
        if existing_reports > 0:
            print(f"Price reports already present: {existing_reports}")
            return

        stations = list((await db.execute(select(Station).limit(25))).scalars())
        now = datetime.now(timezone.utc)
        for station in stations:
            base = random.uniform(1.39, 1.69)
            for fuel, delta in [
                (FuelType.regular, 0.0),
                (FuelType.midgrade, 0.12),
                (FuelType.premium, 0.20),
                (FuelType.diesel, 0.08),
            ]:
                if fuel != FuelType.regular and random.random() < 0.4:
                    continue
                hours_ago = random.uniform(0.5, 36)
                db.add(
                    PriceReport(
                        station_id=station.id,
                        fuel_type=fuel,
                        price_millis_per_unit=price_to_millis(
                            base + delta + random.uniform(-0.03, 0.03)
                        ),
                        observed_at=now - timedelta(hours=hours_ago),
                        source=PriceSource.manual,
                        reporter_hash="seed",
                    )
                )
        await db.commit()
        print(f"Seeded demo prices for {len(stations)} stations")


if __name__ == "__main__":
    asyncio.run(main())