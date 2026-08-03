# CheapFuel North America

Open-source map for **crowd-sourced fuel prices** across **Canada and the United States**. Find lower prices nearby and submit what you see at the pump.

![Stack](https://img.shields.io/badge/FastAPI-Python-009688) ![Stack](https://img.shields.io/badge/Next.js-MapLibre-000) ![License](https://img.shields.io/badge/license-MIT-blue)

## Why

Gas prices jump between stations a few kilometres apart. CheapFuel shows the lowest current prices around you so you can fill up for less. Station locations come from OpenStreetMap; live prices come from drivers like you.

## Features

- Clustered gas-station inventory with custom pump symbols
- Country-scale OpenStreetMap imports for Canada and the US
- Cheapest-nearby list with CAD/litre and USD/gallon support
- Anonymous price reports (rate-limited)
- Freshness: dim after 48h, hide after 7 days
- Ontario average context (NRCan-style seed)
- Docker Compose one-command local run

## Quick start

```bash
cp .env.example .env
docker compose up --build db api
```

In a second terminal:

```bash
docker compose exec api python -m app.seed
cd apps/web && npm install && npm run dev
```

Then open:

- App: http://localhost:3000
- API: http://localhost:8001/docs

The API is published on host port **8001** (mapped from container 8000). The seed step adds a small KWCG development dataset and demo prices so the map is useful immediately.

### Dev without Docker (optional)

**Database:** PostGIS 16 on `localhost:5432` with user/db/password `cheapfuel`.

```bash
# API
cd apps/api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# Web
cd apps/web
npm install
NEXT_PUBLIC_API_URL=http://localhost:8001 npm run dev
```

## How data works

| Data | Source |
|------|--------|
| Station locations | OpenStreetMap (`amenity=fuel`) |
| Pump prices | User submissions |
| Regional average | Seeded Ontario context (update from NRCan weekly) |

**Not used:** GasBuddy scraping or other ToS-restricted feeds. This project stays legally clean for open source.

### Canada and US station inventory

The bulk importer downloads the daily Geofabrik OpenStreetMap extract, filters it with `osmium-tool`, then streams fuel nodes and ways into PostGIS in batches. Imports are idempotent and stations removed from the newest country extract are marked inactive.

```bash
# Rebuild once to install osmium and the importer dependencies
docker compose up --build -d db api

# Canada, then the United States
make import-ca
make import-us
```

The current extracts are approximately 5.9 GB for Canada and 11.2 GB for the US. Keep at least 35 GB free for downloads and filtered working files; the US import can take hours depending on disk and network speed. Files are stored in the ignored local `data/` directory.

For production, run the same commands as scheduled jobs during low-traffic hours. Geofabrik updates extracts daily. State/province extracts can be imported separately for faster incremental refreshes by passing `--keep-missing`; missing-station deactivation is only safe after a complete country import.

### Small development OSM sync

```bash
curl -X POST http://localhost:8001/internal/sync/osm \
  -H "X-Sync-Token: $SYNC_TOKEN"
```

Default sync token for local Docker: `local-dev-sync-token`. This endpoint only refreshes the original KWCG development bounding box; use the bulk importer for national coverage.

## API overview

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/stations/nearby?lat=&lon=&fuel=regular` | Stations + latest price |
| GET | `/stations/{id}` | Detail + recent reports |
| POST | `/prices` | Submit CAD/litre or USD/gallon price |
| GET | `/averages/ontario` | Regional context |
| POST | `/internal/sync/osm` | Refresh stations |

## Project layout

```
apps/api/     FastAPI + SQLAlchemy + PostGIS
apps/web/     Next.js (App Router) + MapLibre
docker-compose.yml
```

## License & attribution

- Code: [MIT](LICENSE)
- Map data: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors ([ODbL](https://opendatacommons.org/licenses/odbl/))
- Regional averages: inspired by Natural Resources Canada fuel price publications

See [CONTRIBUTING.md](CONTRIBUTING.md) to help grow coverage.