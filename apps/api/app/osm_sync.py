import httpx
from geoalchemy2.elements import WKTElement
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.fallback_stations import FALLBACK_STATIONS
from app.models import Station

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "http://overpass-api.de/api/interpreter",
]

HEADERS = {
    "User-Agent": "CheapFuel-KWCG/0.1 (open-source gas prices; local-dev)",
    "Accept": "application/json",
}


def _build_query() -> str:
    s, n, w, e = settings.kwcg_south, settings.kwcg_north, settings.kwcg_west, settings.kwcg_east
    return f"""
    [out:json][timeout:60];
    (
      node["amenity"="fuel"]({s},{w},{n},{e});
      way["amenity"="fuel"]({s},{w},{n},{e});
    );
    out center tags;
    """


def _station_fields(el: dict) -> tuple[int, str, str | None, str | None, str | None, float, float] | None:
    tags = el.get("tags") or {}
    if el["type"] == "node":
        lat, lon = el.get("lat"), el.get("lon")
    else:
        center = el.get("center") or {}
        lat, lon = center.get("lat"), center.get("lon")
    if lat is None or lon is None:
        return None

    osm_id = int(el["id"]) if el["type"] == "node" else -int(el["id"])
    name = tags.get("name") or tags.get("brand") or "Gas Station"
    brand = tags.get("brand") or tags.get("operator")
    city = tags.get("addr:city")
    street = tags.get("addr:street")
    housenumber = tags.get("addr:housenumber")
    address = None
    if street:
        address = f"{housenumber} {street}".strip() if housenumber else street
    return osm_id, name, brand, city, address, float(lat), float(lon)


async def fetch_osm_stations() -> list[dict]:
    query = _build_query()
    last_error: Exception | None = None
    async with httpx.AsyncClient(timeout=90.0, headers=HEADERS, follow_redirects=True) as client:
        for url in OVERPASS_URLS:
            try:
                resp = await client.post(url, content=query.encode("utf-8"), headers={
                    **HEADERS,
                    "Content-Type": "application/x-www-form-urlencoded",
                })
                # Overpass expects data= form field
                if resp.status_code >= 400:
                    resp = await client.post(url, data={"data": query})
                resp.raise_for_status()
                return resp.json().get("elements", [])
            except Exception as exc:
                last_error = exc
                continue
    raise RuntimeError(f"All Overpass endpoints failed: {last_error}")


async def _upsert_station(
    db: AsyncSession,
    osm_id: int,
    name: str,
    brand: str | None,
    city: str | None,
    address: str | None,
    lat: float,
    lon: float,
) -> None:
    point = WKTElement(f"POINT({lon} {lat})", srid=4326)
    result = await db.execute(select(Station).where(Station.osm_id == osm_id))
    station = result.scalar_one_or_none()
    if station is None:
        db.add(
            Station(
                osm_id=osm_id,
                name=name,
                brand=brand,
                city=city,
                region="ON",
                country_code="CA",
                address=address,
                source="osm",
                location=point,
            )
        )
    else:
        station.name = name
        station.brand = brand
        station.city = city
        station.region = station.region or "ON"
        station.country_code = station.country_code or "CA"
        station.source = "osm"
        station.is_active = True
        station.address = address
        station.location = point


async def sync_fallback_stations(db: AsyncSession) -> int:
    for row in FALLBACK_STATIONS:
        await _upsert_station(
            db,
            row["osm_id"],
            row["name"],
            row["brand"],
            row["city"],
            row["address"],
            row["lat"],
            row["lon"],
        )
    await db.commit()
    return len(FALLBACK_STATIONS)


async def sync_stations(db: AsyncSession) -> int:
    try:
        elements = await fetch_osm_stations()
    except Exception:
        return await sync_fallback_stations(db)

    upserted = 0
    for el in elements:
        fields = _station_fields(el)
        if fields is None:
            continue
        osm_id, name, brand, city, address, lat, lon = fields
        await _upsert_station(db, osm_id, name, brand, city, address, lat, lon)
        upserted += 1

    if upserted == 0:
        return await sync_fallback_stations(db)

    await db.commit()
    return upserted


async def ensure_postgis(db: AsyncSession) -> None:
    await db.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
    await db.commit()