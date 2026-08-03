"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { FuelType, RegionalAverage, StationNearby } from "@/lib/api";
import { fetchNearby, fetchOntarioAverages, formatPrice } from "@/lib/api";
import StationList from "@/components/StationList";
import SubmitSheet from "@/components/SubmitSheet";
import type { UserLocation } from "@/components/GasMap";
import type { SortMode } from "@/components/StationList";

const GasMap = dynamic(() => import("@/components/GasMap"), { ssr: false });

const KWCG: [number, number] = [-80.4, 43.45];
const FUELS: { value: FuelType; label: string }[] = [
  { value: "regular", label: "Regular" },
  { value: "midgrade", label: "Mid" },
  { value: "premium", label: "Premium" },
  { value: "diesel", label: "Diesel" },
];

function geoErrorMessage(code: number): string {
  switch (code) {
    case 1:
      return "Location permission denied. Allow location for this site in your browser settings, then try again.";
    case 2:
      return "Location unavailable. Check that Location Services are on, then try again.";
    case 3:
      return "Location timed out. Try again outdoors or near a window.";
    default:
      return "Could not get your location.";
  }
}

export default function AppShell() {
  const [center, setCenter] = useState<[number, number]>(KWCG);
  const [query, setQuery] = useState({ lat: KWCG[1], lon: KWCG[0] });
  const [fuel, setFuel] = useState<FuelType>("regular");
  const [stations, setStations] = useState<StationNearby[]>([]);
  const [averages, setAverages] = useState<RegionalAverage[]>([]);
  const [selected, setSelected] = useState<StationNearby | null>(null);
  const [userLocation, setUserLocation] = useState<UserLocation | null>(null);
  const [flyToken, setFlyToken] = useState(0);
  const [mapZoom, setMapZoom] = useState(11.4);
  const [locating, setLocating] = useState(false);
  const [following, setFollowing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pricedOnly, setPricedOnly] = useState(false);
  const [search, setSearch] = useState("");
  const [sortMode, setSortMode] = useState<SortMode>("price");
  const [radiusKm, setRadiusKm] = useState(15);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const watchIdRef = useRef<number | null>(null);
  const moveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = useCallback((lat: number, lon: number, fuelType: FuelType) => {
    const controller = new AbortController();
    setLoading(true);
    fetchNearby(lat, lon, fuelType, radiusKm, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setStations(data);
          setLastUpdated(new Date());
          setError(null);
        }
      })
      .catch((loadError: unknown) => {
        if (
          !controller.signal.aborted &&
          !(loadError instanceof DOMException && loadError.name === "AbortError")
        ) {
          setError("Could not reach the API. Is the backend running?");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [radiusKm]);

  useEffect(() => {
    const cancel = load(query.lat, query.lon, fuel);
    return cancel;
  }, [query.lat, query.lon, fuel, load]);

  useEffect(() => {
    fetchOntarioAverages()
      .then(setAverages)
      .catch(() => setAverages([]));
  }, []);

  useEffect(() => {
    return () => {
      if (watchIdRef.current != null) {
        navigator.geolocation.clearWatch(watchIdRef.current);
      }
      if (moveTimerRef.current != null) {
        clearTimeout(moveTimerRef.current);
      }
    };
  }, []);

  const ontarioAvg = useMemo(
    () => averages.find((a) => a.fuel_type === fuel)?.price ?? null,
    [averages, fuel]
  );
  const areaAverage = stations[0]?.country_code === "CA" && stations[0]?.region === "ON"
    ? ontarioAvg
    : null;

  function applyPosition(pos: GeolocationPosition, fly: boolean) {
    const next: [number, number] = [pos.coords.longitude, pos.coords.latitude];
    setUserLocation({
      lon: next[0],
      lat: next[1],
      accuracy: pos.coords.accuracy,
    });
    setCenter(next);
    setError(null);
    setStatus("Showing your live location");
    if (fly) {
      if (moveTimerRef.current != null) {
        clearTimeout(moveTimerRef.current);
        moveTimerRef.current = null;
      }
      setMapZoom(14);
      setQuery({ lat: next[1], lon: next[0] });
      setFlyToken((n) => n + 1);
    } else {
      // Refresh nearby list only if we've drifted meaningfully
      setQuery((prev) => {
        const dLat = Math.abs(prev.lat - next[1]);
        const dLon = Math.abs(prev.lon - next[0]);
        if (dLat < 0.004 && dLon < 0.004) return prev;
        return { lat: next[1], lon: next[0] };
      });
    }
  }

  function stopWatch() {
    if (watchIdRef.current != null) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }
    setFollowing(false);
  }

  function locate() {
    if (!navigator.geolocation) {
      setError("Geolocation is not available in this browser.");
      return;
    }

    setLocating(true);
    setError(null);
    setStatus("Getting your location…");

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        applyPosition(pos, true);
        setLocating(false);

        // Keep a live blue dot while following
        stopWatch();
        setFollowing(true);
        watchIdRef.current = navigator.geolocation.watchPosition(
          (live) => applyPosition(live, false),
          (err) => {
            setFollowing(false);
            setStatus(null);
            setError(geoErrorMessage(err.code));
          },
          { enableHighAccuracy: true, maximumAge: 5000, timeout: 20000 }
        );
      },
      (err) => {
        setLocating(false);
        setFollowing(false);
        setStatus(null);
        setError(geoErrorMessage(err.code));
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 }
    );
  }

  function onMoveEnd(lat: number, lon: number) {
    const dLat = Math.abs(lat - query.lat);
    const dLon = Math.abs(lon - query.lon);
    if (dLat < 0.008 && dLon < 0.008) return;
    // User panned away — stop auto-follow camera but keep the blue dot
    if (following) {
      stopWatch();
      setStatus("Live tracking paused — tap Locate me to resume");
    }
    if (moveTimerRef.current != null) {
      clearTimeout(moveTimerRef.current);
    }
    moveTimerRef.current = setTimeout(() => {
      setQuery({ lat, lon });
      moveTimerRef.current = null;
    }, 300);
  }

  function selectStation(station: StationNearby) {
    setSelected(station);
    setCenter([station.lon, station.lat]);
    setMapZoom(15);
    setFlyToken((n) => n + 1);
  }

  function refresh() {
    load(query.lat, query.lon, fuel);
  }

  return (
    <div
      className="relative w-full overflow-hidden text-chrome"
      style={{ height: "100dvh", minHeight: "100vh", background: "#0e1012" }}
    >
      <GasMap
        stations={stations}
        center={center}
        zoom={mapZoom}
        flyToken={flyToken}
        userLocation={userLocation}
        selectedId={selected?.id ?? null}
        onSelect={selectStation}
        onMoveEnd={onMoveEnd}
      />
      <div className="map-vignette pointer-events-none absolute inset-0 z-10" />

      <header className="pointer-events-none absolute inset-x-0 top-0 z-20 p-3 md:right-[400px] md:p-4">
        <div className="pointer-events-auto max-w-xl">
          <div className="panel-surface rounded-[22px] px-4 py-3.5 md:px-4">
            <div className="flex items-center justify-between gap-4">
              <div className="flex min-w-0 items-center gap-3">
                <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-amber text-xs font-bold tracking-tight text-asphalt shadow-[0_8px_24px_rgba(240,162,2,0.22)]">
                  CF
                </div>
                <div className="min-w-0">
                  <p className="text-[9px] font-semibold uppercase tracking-[0.24em] text-amber">
                    North America · Live map
                  </p>
                  <h1 className="truncate text-2xl font-semibold tracking-[-0.04em] text-chrome">
                    CheapFuel
                  </h1>
                </div>
              </div>
              {areaAverage != null && (
                <div className="shrink-0 rounded-xl border border-white/8 bg-black/25 px-3 py-2 text-right">
                  <p className="text-[9px] uppercase tracking-[0.14em] text-muted">Area average</p>
                  <p className="text-base font-semibold tabular-nums text-chrome">
                    {formatPrice(areaAverage)}
                    <span className="text-xs font-normal text-muted">/L</span>
                  </p>
                </div>
              )}
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={locate}
                disabled={locating}
                className={`inline-flex items-center gap-2 rounded-xl bg-amber px-3.5 py-2 text-xs font-semibold text-asphalt transition hover:bg-amber-deep disabled:opacity-70 ${
                  following ? "" : "locate-pulse"
                }`}
              >
                <span
                  className={`inline-block h-2 w-2 rounded-full ${
                    following ? "bg-fresh" : locating ? "bg-asphalt/40" : "bg-asphalt"
                  }`}
                />
                {locating ? "Locating…" : following ? "Live · following" : "Locate me"}
              </button>

              <div className="flex rounded-xl border border-white/8 bg-black/25 p-1">
                {FUELS.map((f) => (
                  <button
                    key={f.value}
                    type="button"
                    onClick={() => setFuel(f.value)}
                    aria-pressed={fuel === f.value}
                    className={`rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition ${
                      fuel === f.value
                        ? "bg-white/15 text-chrome"
                        : "text-muted hover:text-chrome"
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
              <label className="flex items-center gap-1.5 rounded-xl border border-white/8 bg-black/25 px-2.5 py-2 text-[11px] text-muted">
                <span>Within</span>
                <select
                  value={radiusKm}
                  onChange={(event) => setRadiusKm(Number(event.target.value))}
                  className="bg-transparent font-medium text-chrome outline-none"
                  aria-label="Search radius"
                >
                  <option value={5}>5 km</option>
                  <option value={10}>10 km</option>
                  <option value={15}>15 km</option>
                  <option value={25}>25 km</option>
                  <option value={50}>50 km</option>
                  <option value={100}>100 km</option>
                </select>
              </label>
            </div>

            {status && !error && (
              <p role="status" aria-live="polite" className="mt-2 text-xs text-fresh">
                {status}
              </p>
            )}
            {error && (
              <p role="alert" className="mt-2 text-xs text-[var(--danger)]">
                {error}
              </p>
            )}
          </div>
        </div>
      </header>

      <StationList
        stations={stations}
        fuel={fuel}
        selectedId={selected?.id ?? null}
        areaAverage={areaAverage}
        pricedOnly={pricedOnly}
        onPricedOnlyChange={setPricedOnly}
        search={search}
        onSearchChange={setSearch}
        sortMode={sortMode}
        onSortModeChange={setSortMode}
        lastUpdated={lastUpdated}
        onRefresh={refresh}
        onSelect={selectStation}
        loading={loading}
      />

      {selected && (
        <SubmitSheet
          station={selected}
          defaultFuel={fuel}
          areaAverage={areaAverage}
          onClose={() => setSelected(null)}
          onSubmitted={() => load(query.lat, query.lon, fuel)}
        />
      )}

      <footer className="pointer-events-none absolute bottom-[46vh] left-3 z-20 md:bottom-4 md:left-4">
        <p className="pointer-events-auto max-w-[14rem] rounded-md bg-black/40 px-2 py-1 text-[10px] leading-relaxed text-muted/90 backdrop-blur">
          Map © CARTO · © OSM · Prices crowd-submitted
        </p>
      </footer>
    </div>
  );
}