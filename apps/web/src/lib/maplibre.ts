import maplibregl from "maplibre-gl";

// Next.js / Turbopack can break the bundled worker, so serve the CSP worker
// from the same origin. The file is copied from maplibre-gl@4.7.1.
if (typeof window !== "undefined") {
  maplibregl.setWorkerUrl("/maplibre-gl-csp-worker.js");
}

export default maplibregl;