from datetime import datetime, timezone

from app.config import settings
from app.schemas import Freshness


def age_hours(observed_at: datetime, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=timezone.utc)
    return max(0.0, (now - observed_at).total_seconds() / 3600)


def classify_freshness(observed_at: datetime, now: datetime | None = None) -> Freshness:
    hours = age_hours(observed_at, now)
    if hours > settings.hide_after_days * 24:
        return Freshness.hidden
    if hours > settings.soft_stale_hours:
        return Freshness.soft_stale
    return Freshness.fresh


def millis_to_price(millis: int) -> float:
    return round(millis / 1000.0, 3)


def price_to_millis(price: float) -> int:
    return int(round(price * 1000))