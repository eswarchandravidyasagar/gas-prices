from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.osm_sync import sync_stations
from app.schemas import SyncResult

router = APIRouter(prefix="/internal", tags=["internal"])


@router.post("/sync/osm", response_model=SyncResult)
async def sync_osm(
    db: AsyncSession = Depends(get_db),
    x_sync_token: str | None = Header(default=None),
):
    if x_sync_token != settings.sync_token:
        raise HTTPException(status_code=401, detail="Invalid sync token")
    try:
        upserted = await sync_stations(db)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OSM sync failed: {exc}") from exc
    return SyncResult(upserted=upserted, message=f"Synced {upserted} stations from OpenStreetMap")