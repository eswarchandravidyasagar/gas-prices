from datetime import datetime, timedelta, timezone
from hashlib import sha256

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import RateLimitBucket


def client_key(request: Request, fingerprint: str | None = None) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    ip = (forwarded.split(",")[0].strip() if forwarded else None) or (
        request.client.host if request.client else "unknown"
    )
    raw = f"{ip}:{fingerprint or ''}"
    return sha256(raw.encode()).hexdigest()


async def check_and_increment(db: AsyncSession, key: str) -> None:
    now = datetime.now(timezone.utc)
    result = await db.execute(select(RateLimitBucket).where(RateLimitBucket.key == key))
    bucket = result.scalar_one_or_none()
    if bucket is None:
        db.add(RateLimitBucket(key=key, count=1, window_start=now))
        await db.commit()
        return

    if now - bucket.window_start >= timedelta(hours=1):
        bucket.window_start = now
        bucket.count = 1
    else:
        if bucket.count >= settings.price_rate_limit_per_hour:
            raise HTTPException(status_code=429, detail="Too many price submissions. Try again later.")
        bucket.count += 1
    await db.commit()