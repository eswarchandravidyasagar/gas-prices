"use client";

import { useEffect, useRef, useState } from "react";
import type { FuelType, StationNearby } from "@/lib/api";
import {
  formatAge,
  formatMoney,
  formatPrice,
  stationPriceContext,
  submitPrice,
} from "@/lib/api";

const FUELS: { value: FuelType; label: string }[] = [
  { value: "regular", label: "Regular" },
  { value: "midgrade", label: "Mid-grade" },
  { value: "premium", label: "Premium" },
  { value: "diesel", label: "Diesel" },
];

type Props = {
  station: StationNearby;
  defaultFuel: FuelType;
  areaAverage: number | null;
  onClose: () => void;
  onSubmitted: () => void;
};

export default function SubmitSheet({
  station,
  defaultFuel,
  areaAverage,
  onClose,
  onSubmitted,
}: Props) {
  const priceContext = stationPriceContext(station);
  const fillAmount = priceContext.unit === "litre" ? 50 : 15;
  const [fuel, setFuel] = useState<FuelType>(defaultFuel);
  const [price, setPrice] = useState(
    station.price != null
      ? station.price.toFixed(3)
      : priceContext.unit === "litre"
        ? "1.499"
        : "3.499"
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const priceInputRef = useRef<HTMLInputElement>(null);
  const onCloseRef = useRef(onClose);
  const directionsUrl = `https://www.google.com/maps/dir/?api=1&destination=${station.lat},${station.lon}`;
  const savings =
    station.price != null && areaAverage != null
      ? Math.max(0, areaAverage - station.price)
      : null;

  onCloseRef.current = onClose;

  useEffect(() => {
    const previousFocus = document.activeElement instanceof HTMLElement
      ? document.activeElement
      : null;
    priceInputRef.current?.focus();
    return () => previousFocus?.focus();
  }, []);

  function onDialogKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onCloseRef.current();
      return;
    }
    if (event.key !== "Tab") return;

    const focusable = Array.from(
      dialogRef.current?.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
      ) ?? []
    );
    if (focusable.length === 0) {
      event.preventDefault();
      dialogRef.current?.focus();
      return;
    }
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const value = Number(price);
      if (!Number.isFinite(value)) throw new Error("Enter a valid price");
      await submitPrice(station.id, fuel, value, priceContext.currency, priceContext.unit);
      setDone(true);
      onSubmitted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submit failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center md:justify-end md:p-5">
      <div
        className="absolute inset-0 bg-black/55 backdrop-blur-[2px]"
        aria-hidden="true"
        onMouseDown={onClose}
      />
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={`report-price-title-${station.id}`}
        tabIndex={-1}
        onKeyDown={onDialogKeyDown}
        className="sheet-up relative w-full max-w-lg rounded-t-2xl border border-white/10 bg-[#141618]/95 p-5 shadow-2xl backdrop-blur-xl md:w-[380px] md:rounded-2xl"
      >
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-[0.18em] text-amber">
              Report price
            </p>
            <h2
              id={`report-price-title-${station.id}`}
              className="mt-1 text-xl font-semibold text-chrome"
            >
              {station.name}
            </h2>
            <p className="mt-1 text-sm text-muted">
              {[station.address, station.city, station.region].filter(Boolean).join(" · ") ||
                "Location unavailable"}
              {station.price != null && (
                <>
                  {" · "}
                  {formatPrice(station.price)} {formatAge(station.age_hours)}
                </>
              )}
            </p>
            {savings != null && savings > 0.01 && (
              <p className="mt-2 text-xs text-fresh">
                Save about {formatMoney(savings * fillAmount, priceContext.currency)} on a{" "}
                {fillAmount} {priceContext.unitLabel} fill-up
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md px-2 py-1 text-sm text-muted hover:bg-white/5 hover:text-chrome"
          >
            Close
          </button>
        </div>

        {done ? (
          <div className="space-y-3">
            <p
              role="status"
              aria-live="polite"
              className="rounded-lg bg-fresh/15 px-3 py-3 text-sm text-fresh"
            >
              Thanks — price posted. You just helped someone save on a fill-up.
            </p>
            <button
              type="button"
              onClick={onClose}
              className="w-full rounded-lg border border-white/10 py-2.5 text-sm font-medium text-chrome hover:bg-white/5"
            >
              Back to map
            </button>
          </div>
        ) : (
          <form onSubmit={onSubmit} className="space-y-4">
            <div className="grid grid-cols-4 gap-2">
              {FUELS.map((f) => (
                <button
                  key={f.value}
                  type="button"
                  onClick={() => setFuel(f.value)}
                  aria-pressed={fuel === f.value}
                  className={`rounded-md px-2 py-2 text-xs font-medium transition ${
                    fuel === f.value
                      ? "bg-amber text-asphalt"
                      : "bg-white/5 text-muted hover:bg-white/10"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>

            <label className="block">
              <span className="mb-1 block text-xs uppercase tracking-wider text-muted">
                {priceContext.currency} / {priceContext.unitLabel}
              </span>
              <div className="flex items-center gap-2 rounded-lg border border-white/10 bg-asphalt px-3 py-2">
                <span className="text-amber">$</span>
                <input
                  ref={priceInputRef}
                  inputMode="decimal"
                  value={price}
                  onChange={(e) => setPrice(e.target.value)}
                  className="w-full bg-transparent text-2xl font-semibold tracking-tight outline-none"
                  aria-describedby="price-help"
                  required
                />
              </div>
              <span id="price-help" className="mt-1 block text-[11px] text-muted">
                Enter the pump price, for example{" "}
                {priceContext.unit === "litre" ? "1.529" : "3.599"}
              </span>
            </label>

            {error && (
              <p role="alert" className="text-sm text-[var(--danger)]">
                {error}
              </p>
            )}

            <div className="grid grid-cols-2 gap-2">
              <a
                href={directionsUrl}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-white/10 py-3 text-center text-sm font-medium text-chrome transition hover:bg-white/5"
              >
                Directions
              </a>
              <button
                type="submit"
                disabled={busy}
                className="rounded-lg bg-amber py-3 text-sm font-semibold text-asphalt transition hover:bg-amber-deep disabled:opacity-60"
              >
                {busy ? "Submitting…" : "Submit price"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}