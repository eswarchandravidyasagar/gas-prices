import argparse
from pathlib import Path
import shutil
import subprocess

import httpx
import osmium
import psycopg

from app.config import settings

EXTRACT_URLS = {
    "CA": "https://download.geofabrik.de/north-america/canada-latest.osm.pbf",
    "US": "https://download.geofabrik.de/north-america/us-latest.osm.pbf",
}

UPSERT_SQL = """
INSERT INTO stations (
    osm_id, name, brand, city, region, country_code, address, source,
    is_active, source_updated_at, location, created_at, updated_at
)
VALUES (
    %s, %s, %s, %s, %s, %s, %s, 'osm', true, now(),
    ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, now(), now()
)
ON CONFLICT (osm_id) DO UPDATE SET
    name = EXCLUDED.name,
    brand = EXCLUDED.brand,
    city = EXCLUDED.city,
    region = EXCLUDED.region,
    country_code = EXCLUDED.country_code,
    address = EXCLUDED.address,
    source = 'osm',
    is_active = true,
    source_updated_at = now(),
    location = EXCLUDED.location,
    updated_at = now()
"""


def database_dsn() -> str:
    return settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)


def download_extract(country_code: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = EXTRACT_URLS[country_code]
    downloaded = 0
    next_report = 500 * 1024 * 1024

    print(f"Downloading {country_code} OSM extract to {destination}")
    with httpx.stream("GET", url, follow_redirects=True, timeout=None) as response:
        response.raise_for_status()
        with destination.open("wb") as output:
            for chunk in response.iter_bytes(chunk_size=1024 * 1024):
                output.write(chunk)
                downloaded += len(chunk)
                if downloaded >= next_report:
                    print(f"Downloaded {downloaded / 1024**3:.1f} GB")
                    next_report += 500 * 1024 * 1024


def filter_fuel_objects(source: Path, destination: Path) -> None:
    if shutil.which("osmium") is None:
        raise RuntimeError(
            "osmium-tool is required. Use the API Docker image or install it locally."
        )

    print(f"Filtering fuel stations and their referenced nodes to {destination}")
    subprocess.run(
        [
            "osmium",
            "tags-filter",
            str(source),
            "n/amenity=fuel",
            "w/amenity=fuel",
            "-o",
            str(destination),
            "--overwrite",
        ],
        check=True,
    )


class FuelStationHandler(osmium.SimpleHandler):
    def __init__(self, connection, country_code: str, batch_size: int):
        super().__init__()
        self.connection = connection
        self.country_code = country_code
        self.batch_size = batch_size
        self.rows = []
        self.imported = 0

    def node(self, node) -> None:
        if node.tags.get("amenity") != "fuel" or not node.location.valid():
            return
        self._queue(node.id, node.tags, node.location.lon, node.location.lat)

    def way(self, way) -> None:
        if way.tags.get("amenity") != "fuel":
            return

        locations = [node.location for node in way.nodes if node.location.valid()]
        if not locations:
            return

        lon = sum(location.lon for location in locations) / len(locations)
        lat = sum(location.lat for location in locations) / len(locations)
        self._queue(-way.id, way.tags, lon, lat)

    def _queue(self, osm_id: int, tags, lon: float, lat: float) -> None:
        brand = tags.get("brand") or tags.get("operator")
        name = tags.get("name") or brand or "Gas Station"
        house_number = tags.get("addr:housenumber")
        street = tags.get("addr:street")
        address = " ".join(part for part in (house_number, street) if part) or None

        self.rows.append(
            (
                osm_id,
                name[:255],
                brand[:128] if brand else None,
                (tags.get("addr:city") or tags.get("addr:town") or tags.get("addr:village") or None),
                (tags.get("addr:state") or tags.get("addr:province") or None),
                self.country_code,
                address[:255] if address else None,
                lon,
                lat,
            )
        )
        if len(self.rows) >= self.batch_size:
            self.flush()

    def flush(self) -> None:
        if not self.rows:
            return
        with self.connection.cursor() as cursor:
            cursor.executemany(UPSERT_SQL, self.rows)
        self.connection.commit()
        self.imported += len(self.rows)
        self.rows.clear()
        print(f"Upserted {self.imported:,} fuel stations", flush=True)


def import_extract(
    country_code: str,
    pbf_path: Path,
    batch_size: int,
    skip_filter: bool = False,
    keep_missing: bool = False,
) -> int:
    if not pbf_path.is_file():
        raise FileNotFoundError(f"OSM extract not found: {pbf_path}")

    input_path = pbf_path
    if not skip_filter:
        input_path = pbf_path.parent / f"{country_code.lower()}-fuel.osm.pbf"
        filter_fuel_objects(pbf_path, input_path)

    with psycopg.connect(database_dsn()) as connection:
        import_started_at = connection.execute("SELECT now()").fetchone()[0]
        handler = FuelStationHandler(connection, country_code, batch_size)
        handler.apply_file(str(input_path), locations=True, idx="flex_mem")
        handler.flush()
        if not keep_missing:
            deactivated = connection.execute(
                """
                UPDATE stations
                SET is_active = false, updated_at = now()
                WHERE country_code = %s
                  AND source = 'osm'
                  AND source_updated_at < %s
                  AND is_active = true
                """,
                (country_code, import_started_at),
            ).rowcount
            connection.commit()
            print(f"Deactivated {deactivated:,} stations missing from the latest extract")
        return handler.imported


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Stream OpenStreetMap fuel stations into PostGIS."
    )
    parser.add_argument("--country", choices=sorted(EXTRACT_URLS), required=True)
    parser.add_argument("--pbf", type=Path)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download the latest Geofabrik extract before importing.",
    )
    parser.add_argument("--batch-size", type=int, default=2000)
    parser.add_argument(
        "--skip-filter",
        action="store_true",
        help="Input is already a small fuel-only PBF with referenced nodes.",
    )
    parser.add_argument(
        "--keep-missing",
        action="store_true",
        help="Do not deactivate old rows; required when importing a state or province.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    pbf_path = args.pbf or Path("data") / f"{args.country.lower()}-latest.osm.pbf"

    if args.download:
        download_extract(args.country, pbf_path)

    imported = import_extract(
        args.country,
        pbf_path,
        args.batch_size,
        args.skip_filter,
        args.keep_missing,
    )
    print(f"Finished: {imported:,} {args.country} fuel stations upserted")


if __name__ == "__main__":
    main()
