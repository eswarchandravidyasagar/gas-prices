# Contributing to CheapFuel KWCG

Thanks for helping drivers in Kitchener, Waterloo, Cambridge, and Guelph find cheaper fuel.

## Ways to contribute

1. **Report a price** in the app (no account needed).
2. **Improve station data** on [OpenStreetMap](https://www.openstreetmap.org/) — add or fix `amenity=fuel` nodes/ways with name, brand, and address tags in the KWCG area. Re-run the OSM sync to pull updates.
3. **Code** — fix bugs, improve UX, expand docs, or harden rate limiting.

## Local development

```bash
docker compose up --build
# In another terminal, after the API is healthy:
docker compose exec api python -m app.seed
```

- Web: http://localhost:3000
- API docs: http://localhost:8001/docs

### Manual OSM sync

```bash
curl -X POST http://localhost:8001/internal/sync/osm \
  -H "X-Sync-Token: local-dev-sync-token"
```

## Pull requests

- Keep PRs focused and small.
- Match existing style (Python FastAPI / Next.js + Tailwind).
- Do not add scrapers for third-party gas price sites.
- Include a short note on how you tested.

## Code of conduct

Be respectful. This project is for saving people money on fuel — keep discussions constructive.