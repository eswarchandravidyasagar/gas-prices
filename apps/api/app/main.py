from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.routers import averages, internal, prices, stations
from app.schemas import HealthOut


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="CheapFuel North America API",
    description="Crowd-sourced fuel prices across Canada and the United States",
    version="0.2.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stations.router)
app.include_router(prices.router)
app.include_router(averages.router)
app.include_router(internal.router)


@app.get("/health", response_model=HealthOut)
async def health():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return HealthOut(status="ok", service="cheapfuel-api")


@app.get("/")
async def root():
    return {
        "name": "CheapFuel North America",
        "docs": "/docs",
        "region": "Canada and United States",
    }