# CheapFuel free deployment plan

## Recommended stack

- **Web:** Vercel Hobby
- **API:** Render free web service
- **Database:** Supabase free Postgres with PostGIS
- **Source and CI:** GitHub

Free-plan limits change over time. Confirm current quotas before importing national station data.

## Important constraints

- Free API services may sleep when idle, making the first request slow.
- Do not run the Canada or US OSM import inside a free API instance. Download and process extracts locally, then write the station records to the hosted database.
- Keep the downloaded `.osm.pbf` files outside Supabase; only station and price records belong in Postgres.
- Supabase's free database may eventually be too small for full North American coverage and long-term price history.

## 1. Prepare the repository

1. Create a GitHub repository and push this project.
2. Keep `.env`, credentials, database URLs, and sync tokens out of Git.
3. Confirm GitHub Actions passes:
   - API tests and compilation
   - Alembic migrations
   - Web lint, typecheck, tests, and build
4. Generate a production sync token:

   ```bash
   openssl rand -hex 32
   ```

## 2. Create the Supabase database

1. Create a free Supabase project in a region near the intended users.
2. Open the SQL editor and enable PostGIS:

   ```sql
   create extension if not exists postgis;
   ```

3. Copy the database connection string from Supabase.
4. Convert its scheme for the API from `postgresql://` to `postgresql+asyncpg://`.
5. Use the Supabase pooler connection if direct IPv6 connectivity is unavailable from the API host.
6. Run migrations from a trusted local environment:

   ```bash
   cd apps/api
   DATABASE_URL="<production-url>" .venv/bin/alembic upgrade head
   ```

7. Seed only the regional averages and a small verification dataset initially.

## 3. Deploy the FastAPI service on Render

1. Create a new Render web service from the GitHub repository.
2. Select Docker deployment.
3. Set the service root directory to `apps/api`.
4. Use the repository's API `Dockerfile`.
5. Configure:

   ```text
   ENVIRONMENT=production
   DATABASE_URL=<Supabase asyncpg connection URL>
   SYNC_TOKEN=<generated 64-character token>
   CORS_ORIGINS=https://<your-vercel-domain>
   ```

6. Deploy and verify:

   ```text
   https://<render-service>/health
   https://<render-service>/docs
   ```

7. Confirm `/health` returns HTTP 200 and detects database connectivity.

## 4. Deploy the Next.js web app on Vercel

1. Import the same GitHub repository into Vercel.
2. Set the project root directory to `apps/web`.
3. Keep the detected framework as Next.js.
4. Add:

   ```text
   NEXT_PUBLIC_API_URL=https://<render-service>
   ```

5. Deploy the project.
6. Copy the final Vercel domain into the Render `CORS_ORIGINS` variable and redeploy the API.

## 5. Load station data

Start with a small region before loading national data.

1. Configure the production `DATABASE_URL` locally.
2. Import one province or state with `--keep-missing`.
3. Verify database size, API response time, and map payload size.
4. Expand coverage gradually.
5. Run complete country imports only from a machine with sufficient disk, memory, and network capacity.

Never run missing-station deactivation using a partial extract.

## 6. Production checks

- Open the Vercel app on desktop and mobile.
- Verify Canadian prices retain three decimal places and use CAD/litre.
- Verify US prices use USD/gallon.
- Test a location near the border and confirm mixed markets sort by distance.
- Submit a price and confirm it appears after refresh.
- Verify keyboard navigation, Escape-to-close, focus restoration, and reduced motion.
- Confirm API errors are not caused by CORS or SSL configuration.
- Confirm secrets are present only in provider environment settings.

## 7. Free-tier monitoring

Review these weekly:

- Supabase database size and connection usage
- Render cold-start frequency and monthly usage
- Vercel bandwidth and function/build usage
- API response time for `/stations/nearby`
- Price-report table growth

Add retention or archival for old price reports before the database approaches its free quota.

## Alternatives

- **API:** Koyeb, Google Cloud Run's free allowance, or Oracle Cloud Always Free
- **Database:** Neon Postgres with PostGIS, if its current free plan supports the required extension and storage
- **Single-host deployment:** A low-cost VPS is simpler and more predictable once free-tier limits become restrictive

## Recommended rollout order

1. Deploy Supabase and run migrations.
2. Deploy Render API and verify `/health`.
3. Deploy Vercel web and update API CORS.
4. Test with a small regional dataset.
5. Expand station coverage while monitoring database size.
