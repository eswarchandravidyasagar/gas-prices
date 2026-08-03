.PHONY: up down seed import-ca import-us api web

up:
	docker compose up --build -d db api

down:
	docker compose down

seed:
	docker compose exec api python -m app.seed

import-ca:
	docker compose exec api python -m app.import_stations --country CA --pbf /data/ca-latest.osm.pbf --download

import-us:
	docker compose exec api python -m app.import_stations --country US --pbf /data/us-latest.osm.pbf --download

api:
	docker compose logs -f api

web:
	cd apps/web && NEXT_PUBLIC_API_URL=http://localhost:8001 npm run dev