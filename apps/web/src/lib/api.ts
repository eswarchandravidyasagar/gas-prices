const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8001";

export type FuelType = "regular" | "midgrade" | "premium" | "diesel";
export type Freshness = "fresh" | "soft_stale" | "hidden";
export type Currency = "CAD" | "USD";
export type PriceUnit = "litre" | "gallon";

export type StationNearby = {
  id: number;
  osm_id: number;
  name: string;
  brand: string | null;
  city: string | null;
  region: string | null;
  country_code: string | null;
  address: string | null;
  lat: number;
  lon: number;
  distance_km: number;
  price: number | null;
  fuel_type: FuelType | null;
  observed_at: string | null;
  currency: Currency | null;
  unit: PriceUnit | null;
  freshness: Freshness | null;
  age_hours: number | null;
};

export type RegionalAverage = {
  region: string;
  fuel_type: FuelType;
  price: number;
  as_of: string;
  source: string;
  note: string | null;
};

export type StationDetail = {
  id: number;
  osm_id: number;
  name: string;
  brand: string | null;
  city: string | null;
  region: string | null;
  country_code: string | null;
  address: string | null;
  lat: number;
  lon: number;
  latest_prices: Array<{
    id: number;
    fuel_type: FuelType;
    price: number;
    observed_at: string;
    source: string;
    currency: Currency;
    unit: PriceUnit;
    freshness: Freshness;
    age_hours: number;
  }>;
};

function fingerprint(): string {
  if (typeof window === "undefined") return "ssr";
  const key = "cheapfuel_fp";
  let fp = localStorage.getItem(key);
  if (!fp) {
    fp = crypto.randomUUID();
    localStorage.setItem(key, fp);
  }
  return fp;
}

export async function fetchNearby(
  lat: number,
  lon: number,
  fuel: FuelType = "regular",
  radiusKm = 12,
  signal?: AbortSignal
): Promise<StationNearby[]> {
  const params = new URLSearchParams({
    lat: String(lat),
    lon: String(lon),
    fuel,
    radius_km: String(radiusKm),
    limit: "500",
  });
  const res = await fetch(`${API_URL}/stations/nearby?${params}`, { signal });
  if (!res.ok) throw new Error("Failed to load stations");
  return res.json();
}

export async function fetchOntarioAverages(): Promise<RegionalAverage[]> {
  const res = await fetch(`${API_URL}/averages/ontario`);
  if (!res.ok) throw new Error("Failed to load averages");
  return res.json();
}

export async function fetchStation(id: number): Promise<StationDetail> {
  const res = await fetch(`${API_URL}/stations/${id}`);
  if (!res.ok) throw new Error("Failed to load station");
  return res.json();
}

export async function submitPrice(
  stationId: number,
  fuelType: FuelType,
  price: number,
  currency: Currency,
  unit: PriceUnit
): Promise<void> {
  const res = await fetch(`${API_URL}/prices`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Client-Fingerprint": fingerprint(),
    },
    body: JSON.stringify({
      station_id: stationId,
      fuel_type: fuelType,
      price,
      currency,
      unit,
    }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Failed to submit price");
  }
}

export function formatPrice(price: number | null): string {
  if (price == null) return "—";
  return `$${price.toFixed(3)}`;
}

export function formatMoney(value: number, currency: Currency = "CAD"): string {
  return new Intl.NumberFormat(currency === "CAD" ? "en-CA" : "en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

export function stationPriceContext(station: Pick<StationNearby, "country_code">): {
  currency: Currency;
  unit: PriceUnit;
  unitLabel: string;
} {
  if (station.country_code === "US") {
    return { currency: "USD", unit: "gallon", unitLabel: "gal" };
  }
  return { currency: "CAD", unit: "litre", unitLabel: "L" };
}

export function formatAge(hours: number | null): string {
  if (hours == null) return "";
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m ago`;
  if (hours < 24) return `${Math.round(hours)}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}