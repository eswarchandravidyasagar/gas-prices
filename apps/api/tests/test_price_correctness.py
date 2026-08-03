from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException, Request
from pydantic import ValidationError

from app.config import Settings
from app.freshness import classify_freshness, millis_to_price, price_to_millis
from app.market import market_context
from app.models import PriceReport, Station
from app.routers import prices
from app.routers.stations import sort_nearby_results
from app.schemas import Currency, Freshness, FuelType, PriceSubmit, PriceUnit, StationNearby


class FakeSession:
    def __init__(self, country_code: str):
        self.station = Station(id=1, osm_id=1, country_code=country_code)
        self.report: PriceReport | None = None

    async def get(self, _model, _station_id):
        return self.station

    def add(self, report: PriceReport) -> None:
        report.id = 1
        self.report = report

    async def commit(self) -> None:
        pass

    async def refresh(self, _report) -> None:
        pass


def station(
    station_id: int,
    distance_km: float,
    price: float | None,
    currency: Currency | None,
    unit: PriceUnit | None,
) -> StationNearby:
    return StationNearby(
        id=station_id,
        osm_id=station_id,
        name=f"Station {station_id}",
        brand=None,
        city=None,
        region=None,
        country_code="CA" if currency == Currency.CAD else "US",
        address=None,
        lat=43.0,
        lon=-80.0,
        distance_km=distance_km,
        price=price,
        fuel_type=None,
        observed_at=None,
        currency=currency,
        unit=unit,
        freshness=None,
        age_hours=None,
    )


def test_three_decimal_prices_round_trip() -> None:
    assert millis_to_price(price_to_millis(1.529)) == 1.529
    assert millis_to_price(price_to_millis(3.599)) == 3.599


def test_market_contexts_are_country_specific() -> None:
    assert market_context("CA") == ("CAD", "litre")
    assert market_context("US") == ("USD", "gallon")
    assert market_context(None) is None


def test_production_rejects_default_sync_token() -> None:
    with pytest.raises(ValidationError, match="SYNC_TOKEN"):
        Settings(environment="production", sync_token="local-dev-sync-token")


@pytest.mark.asyncio
async def test_submission_rejects_wrong_market_unit() -> None:
    with pytest.raises(HTTPException, match="CAD per litre") as exc:
        await prices.submit_price(
            PriceSubmit(
                station_id=1,
                fuel_type=FuelType.regular,
                price=3.599,
                currency=Currency.USD,
                unit=PriceUnit.gallon,
            ),
            Request({"type": "http", "headers": [], "client": ("127.0.0.1", 1)}),
            FakeSession("CA"),
            "test",
        )
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_submission_preserves_three_decimal_price(monkeypatch) -> None:
    async def allow_submission(_db, _key):
        pass

    monkeypatch.setattr(prices, "check_and_increment", allow_submission)
    db = FakeSession("US")
    result = await prices.submit_price(
        PriceSubmit(
            station_id=1,
            fuel_type=FuelType.regular,
            price=3.599,
            currency=Currency.USD,
            unit=PriceUnit.gallon,
        ),
        Request({"type": "http", "headers": [], "client": ("127.0.0.1", 1)}),
        db,
        "test",
    )

    assert result.price == 3.599
    assert db.report is not None
    assert db.report.price_millis_per_unit == 3599


def test_freshness_boundaries() -> None:
    now = datetime.now(timezone.utc)
    assert classify_freshness(now - timedelta(hours=48), now) == Freshness.fresh
    assert classify_freshness(now - timedelta(hours=49), now) == Freshness.soft_stale
    assert classify_freshness(now - timedelta(days=8), now) == Freshness.hidden


def test_same_market_results_sort_by_price_then_distance() -> None:
    results = [
        station(1, 1.0, 1.699, Currency.CAD, PriceUnit.litre),
        station(2, 3.0, 1.499, Currency.CAD, PriceUnit.litre),
        station(3, 0.5, None, None, None),
    ]

    assert [result.id for result in sort_nearby_results(results)] == [2, 1, 3]


def test_mixed_market_results_sort_only_by_distance() -> None:
    results = [
        station(1, 2.0, 1.499, Currency.CAD, PriceUnit.litre),
        station(2, 1.0, 3.599, Currency.USD, PriceUnit.gallon),
    ]

    assert [result.id for result in sort_nearby_results(results)] == [2, 1]
