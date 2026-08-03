"use client";

import { useMemo } from "react";
import type { FuelType, StationNearby } from "@/lib/api";
import { formatAge, formatMoney, formatPrice, stationPriceContext } from "@/lib/api";

export type SortMode = "price" | "distance";

type Props = {
  stations: StationNearby[];
  fuel: FuelType;
  selectedId: number | null;
  areaAverage: number | null;
  pricedOnly: boolean;
  onPricedOnlyChange: (value: boolean) => void;
  search: string;
  onSearchChange: (value: string) => void;
  sortMode: SortMode;
  onSortModeChange: (value: SortMode) => void;
  lastUpdated: Date | null;
  onRefresh: () => void;
  onSelect: (station: StationNearby) => void;
  loading: boolean;
};

export default function StationList({
  stations,
  fuel,
  selectedId,
  areaAverage,
  pricedOnly,
  onPricedOnlyChange,
  search,
  onSearchChange,
  sortMode,
  onSortModeChange,
  lastUpdated,
  onRefresh,
  onSelect,
  loading,
}: Props) {
  const priced = useMemo(() => stations.filter((station) => station.price != null), [stations]);
  const marketContexts = new Set(priced.map((station) => `${station.currency}:${station.unit}`));
  const hasSingleMarket = marketContexts.size <= 1;
  const best = hasSingleMarket ? priced[0] ?? null : null;
  const visible = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();
    return stations
      .filter((station) => !pricedOnly || station.price != null)
      .filter((station) => {
        if (!normalizedSearch) return true;
        return [station.name, station.brand, station.city, station.region, station.address]
          .filter(Boolean)
          .some((value) => value?.toLowerCase().includes(normalizedSearch));
      })
      .toSorted((a, b) => {
        if (sortMode === "distance" || !hasSingleMarket) {
          return a.distance_km - b.distance_km;
        }
        if (a.price == null) return 1;
        if (b.price == null) return -1;
        return a.price - b.price || a.distance_km - b.distance_km;
      });
  }, [hasSingleMarket, pricedOnly, search, sortMode, stations]);
  const savings =
    best?.price != null && areaAverage != null ? Math.max(0, areaAverage - best.price) : null;
  const priceContext = stationPriceContext(best ?? stations[0] ?? { country_code: null });
  const fillAmount = priceContext.unit === "litre" ? 50 : 15;

  return (
    <aside className="pointer-events-none absolute inset-x-0 bottom-0 z-30 flex max-h-[48vh] flex-col md:inset-y-4 md:left-auto md:right-4 md:max-h-none md:w-[368px]">
      <div className="panel-surface pointer-events-auto flex min-h-0 flex-1 flex-col overflow-hidden rounded-t-[22px] md:rounded-[22px]">
        <div className="border-b border-white/[0.07] px-4 py-4">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-amber">
                Stations nearby
              </p>
              <p aria-live="polite" className="mt-1 text-xs text-muted">
                {loading
                  ? "Updating prices…"
                  : `${stations.length} found · ${priced.length} with ${fuel} prices`}
              </p>
            </div>
            <button
              type="button"
              onClick={() => onPricedOnlyChange(!pricedOnly)}
              aria-pressed={pricedOnly}
              className={`rounded-full border px-3 py-1.5 text-[10px] font-semibold transition ${
                pricedOnly
                  ? "border-amber/40 bg-amber/15 text-amber"
                  : "border-white/10 bg-white/5 text-muted"
              }`}
            >
              {pricedOnly ? "Priced only" : "All stations"}
            </button>
          </div>
          {savings != null && savings > 0.01 && best && (
            <div className="mt-3 rounded-xl border border-amber/15 bg-gradient-to-br from-amber/15 to-amber/[0.04] px-3 py-2.5 text-xs text-amber">
              <p className="font-medium">
                Save {formatMoney(savings * fillAmount, priceContext.currency)} per fill-up
              </p>
              <p className="mt-0.5 truncate text-[11px] text-amber/70">
                {best.name} is {formatPrice(savings)}/{priceContext.unitLabel} below the area
                average
              </p>
            </div>
          )}
          <div className="mt-3 flex gap-2">
            <label className="relative min-w-0 flex-1">
              <span className="sr-only">Search stations</span>
              <input
                type="search"
                value={search}
                onChange={(event) => onSearchChange(event.target.value)}
                placeholder="Search station or city"
                className="w-full rounded-lg border border-white/10 bg-black/25 px-3 py-2 text-xs text-chrome outline-none placeholder:text-muted/70 focus:border-amber/50"
              />
            </label>
            <select
              value={sortMode}
              onChange={(event) => onSortModeChange(event.target.value as SortMode)}
              className="rounded-lg border border-white/10 bg-[#1b1e21] px-2 py-2 text-xs text-chrome outline-none focus:border-amber/50"
              aria-label="Sort stations"
            >
              <option value="price">Lowest price</option>
              <option value="distance">Nearest</option>
            </select>
          </div>
          <div className="mt-2 flex items-center justify-between text-[10px] text-muted">
            <span>
              {lastUpdated
                ? `Updated ${lastUpdated.toLocaleTimeString([], {
                    hour: "numeric",
                    minute: "2-digit",
                  })}`
                : "Waiting for prices"}
            </span>
            <button
              type="button"
              onClick={onRefresh}
              disabled={loading}
              className="font-medium text-chrome transition hover:text-amber disabled:opacity-50"
            >
              {loading ? "Refreshing…" : "Refresh"}
            </button>
          </div>
        </div>

        <ul className="min-h-0 flex-1 space-y-1 overflow-y-auto overscroll-contain p-2">
          {visible.length === 0 && !loading && (
            <li className="px-4 py-10 text-center text-sm text-muted">
              {search
                ? "No stations match your search."
                : "No stations here yet. Pan around or tap Locate me."}
            </li>
          )}
          {visible.map((station) => {
            const isCheapest = station.id === best?.id;
            const selected = station.id === selectedId;
            const underAvg =
              station.price != null && areaAverage != null
                ? areaAverage - station.price
                : null;
            return (
              <li key={station.id}>
                <button
                  type="button"
                  onClick={() => onSelect(station)}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left transition hover:bg-white/[0.045] ${
                    selected ? "bg-white/[0.08] ring-1 ring-inset ring-white/10" : ""
                  }`}
                >
                  <div
                    className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl text-xs font-bold ${
                      isCheapest
                        ? "bg-amber text-asphalt"
                        : "border border-white/8 bg-white/[0.04] text-muted"
                    }`}
                  >
                    {(station.brand || station.name).slice(0, 1).toUpperCase()}
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <p className="truncate text-sm font-medium text-chrome">{station.name}</p>
                      {isCheapest && (
                        <span className="shrink-0 rounded-md bg-amber/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide text-amber">
                          Best
                        </span>
                      )}
                    </div>
                    <p className="mt-0.5 truncate text-[11px] text-muted">
                      {station.distance_km.toFixed(1)} km
                      {station.city ? ` · ${station.city}` : ""}
                      {underAvg != null && underAvg > 0.01
                        ? ` · save ${formatPrice(underAvg)}`
                        : ""}
                    </p>
                  </div>
                  <div className="min-w-[4.5rem] text-right">
                    <p
                      className={`text-lg font-semibold leading-none tabular-nums tracking-tight ${
                        isCheapest
                          ? "text-amber"
                          : station.freshness === "soft_stale"
                            ? "text-stale"
                            : "text-chrome"
                      }`}
                    >
                      {formatPrice(station.price)}
                    </p>
                    <p className="mt-1 text-[11px] text-muted">
                      {station.price != null ? formatAge(station.age_hours) : "tap to add"}
                    </p>
                  </div>
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    </aside>
  );
}