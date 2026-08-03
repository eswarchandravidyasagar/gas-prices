import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import StationList from "@/components/StationList";
import type { Currency, PriceUnit, StationNearby } from "@/lib/api";

function station(
  id: number,
  name: string,
  distance_km: number,
  price: number,
  currency: Currency,
  unit: PriceUnit
): StationNearby {
  return {
    id,
    osm_id: id,
    name,
    brand: null,
    city: null,
    region: null,
    country_code: currency === "CAD" ? "CA" : "US",
    address: null,
    lat: 43,
    lon: -80,
    distance_km,
    price,
    fuel_type: "regular",
    observed_at: new Date().toISOString(),
    currency,
    unit,
    freshness: "fresh",
    age_hours: 1,
  };
}

function renderList(stations: StationNearby[]) {
  render(
    <StationList
      stations={stations}
      fuel="regular"
      selectedId={null}
      areaAverage={null}
      pricedOnly={false}
      onPricedOnlyChange={vi.fn()}
      search=""
      onSearchChange={vi.fn()}
      sortMode="price"
      onSortModeChange={vi.fn()}
      lastUpdated={null}
      onRefresh={vi.fn()}
      onSelect={vi.fn()}
      loading={false}
    />
  );
}

describe("StationList", () => {
  it("sorts comparable prices from lowest to highest", () => {
    renderList([
      station(1, "Expensive", 1, 1.799, "CAD", "litre"),
      station(2, "Cheapest", 4, 1.499, "CAD", "litre"),
    ]);

    const rows = within(screen.getByRole("list")).getAllByRole("button");
    expect(rows[0]).toHaveTextContent("Cheapest");
  });

  it("uses distance ordering for mixed markets", () => {
    renderList([
      station(1, "Canadian", 2, 1.499, "CAD", "litre"),
      station(2, "American", 1, 3.599, "USD", "gallon"),
    ]);

    const rows = within(screen.getByRole("list")).getAllByRole("button");
    expect(rows[0]).toHaveTextContent("American");
    expect(screen.queryByText("Best")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "All stations" })).toHaveAttribute(
      "aria-pressed",
      "false"
    );
  });
});
