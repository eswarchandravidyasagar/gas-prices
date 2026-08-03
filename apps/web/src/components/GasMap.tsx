"use client";

import { useEffect, useRef } from "react";
import maplibregl from "@/lib/maplibre";
import type { StationNearby } from "@/lib/api";

const KWCG_CENTER: [number, number] = [-80.4, 43.45];
const STATION_SOURCE = "station-inventory";

function stationData(stations: StationNearby[], selectedId: number | null) {
  return {
    type: "FeatureCollection" as const,
    features: stations.map((station) => ({
      type: "Feature" as const,
      geometry: {
        type: "Point" as const,
        coordinates: [station.lon, station.lat],
      },
      properties: {
        id: station.id,
        priced: station.price != null,
        selected: station.id === selectedId,
      },
    })),
  };
}

function fuelIcon(color: string): ImageData {
  const canvas = document.createElement("canvas");
  canvas.width = 64;
  canvas.height = 64;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas is unavailable");

  context.fillStyle = color;
  context.beginPath();
  context.roundRect(6, 6, 52, 52, 15);
  context.fill();

  context.fillStyle = "#17191b";
  context.beginPath();
  context.roundRect(18, 15, 22, 35, 3);
  context.fill();
  context.fillStyle = color;
  context.fillRect(22, 20, 14, 10);
  context.fillStyle = "#17191b";
  context.fillRect(15, 47, 29, 4);
  context.lineWidth = 5;
  context.strokeStyle = "#17191b";
  context.beginPath();
  context.moveTo(39, 22);
  context.bezierCurveTo(52, 22, 43, 42, 53, 42);
  context.stroke();

  return context.getImageData(0, 0, 64, 64);
}

export type UserLocation = {
  lon: number;
  lat: number;
  accuracy?: number;
};

type Props = {
  stations: StationNearby[];
  center: [number, number];
  zoom?: number;
  flyToken: number;
  userLocation: UserLocation | null;
  selectedId: number | null;
  onSelect: (station: StationNearby) => void;
  onMoveEnd: (lat: number, lon: number) => void;
};

export default function GasMap({
  stations,
  center,
  zoom = 12.5,
  flyToken,
  userLocation,
  selectedId,
  onSelect,
  onMoveEnd,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const userMarkerRef = useRef<maplibregl.Marker | null>(null);
  const stationsRef = useRef(stations);
  const selectedIdRef = useRef(selectedId);
  const onSelectRef = useRef(onSelect);
  const onMoveEndRef = useRef(onMoveEnd);
  const suppressMoveRef = useRef(false);
  onSelectRef.current = onSelect;
  onMoveEndRef.current = onMoveEnd;
  stationsRef.current = stations;
  selectedIdRef.current = selectedId;

  useEffect(() => {
    const el = containerRef.current;
    if (!el || mapRef.current) return;

    const map = new maplibregl.Map({
      container: el,
      style: {
        version: 8,
        sources: {
          carto: {
            type: "raster",
            tiles: [
              "https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://b.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
              "https://c.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png",
            ],
            tileSize: 256,
            attribution: "&copy; OpenStreetMap &copy; CARTO",
            maxzoom: 20,
          },
        },
        layers: [{ id: "carto", type: "raster", source: "carto" }],
      },
      center: KWCG_CENTER,
      zoom: 11.4,
      attributionControl: { compact: true },
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    map.on("moveend", () => {
      if (suppressMoveRef.current) return;
      const c = map.getCenter();
      onMoveEndRef.current(c.lat, c.lng);
    });

    const resize = () => mapRef.current?.resize();
    map.once("load", () => {
      resize();
      map.addImage("fuel-priced", fuelIcon("#f0a202"), { pixelRatio: 2 });
      map.addImage("fuel-unpriced", fuelIcon("#a7adb4"), { pixelRatio: 2 });
      map.addSource(STATION_SOURCE, {
        type: "geojson",
        data: stationData(stationsRef.current, selectedIdRef.current),
        cluster: true,
        clusterMaxZoom: 13,
        clusterRadius: 52,
      });
      map.addLayer({
        id: "station-clusters",
        type: "circle",
        source: STATION_SOURCE,
        filter: ["has", "point_count"],
        paint: {
          "circle-color": [
            "step",
            ["get", "point_count"],
            "#f5b72e",
            25,
            "#f0a202",
            100,
            "#df7908",
          ],
          "circle-radius": ["step", ["get", "point_count"], 19, 25, 24, 100, 30],
          "circle-stroke-color": "rgba(255,255,255,0.45)",
          "circle-stroke-width": 2.5,
          "circle-blur": 0.08,
        },
      });
      map.addLayer({
        id: "station-cluster-core",
        type: "circle",
        source: STATION_SOURCE,
        filter: ["has", "point_count"],
        paint: {
          "circle-color": "#181a1c",
          "circle-radius": ["step", ["get", "point_count"], 13, 25, 17, 100, 22],
          "circle-opacity": 0.92,
        },
      });
      map.addLayer({
        id: "station-cluster-pumps",
        type: "symbol",
        source: STATION_SOURCE,
        filter: ["has", "point_count"],
        layout: {
          "icon-image": "fuel-priced",
          "icon-size": ["step", ["get", "point_count"], 0.52, 25, 0.62, 100, 0.72],
          "icon-allow-overlap": true,
        },
      });
      map.addLayer({
        id: "station-selected",
        type: "circle",
        source: STATION_SOURCE,
        filter: ["all", ["!", ["has", "point_count"]], ["==", ["get", "selected"], true]],
        paint: {
          "circle-radius": 19,
          "circle-color": "rgba(61,214,140,0.18)",
          "circle-stroke-color": "#3dd68c",
          "circle-stroke-width": 3,
        },
      });
      map.addLayer({
        id: "station-pumps",
        type: "symbol",
        source: STATION_SOURCE,
        filter: ["!", ["has", "point_count"]],
        layout: {
          "icon-image": ["case", ["==", ["get", "priced"], true], "fuel-priced", "fuel-unpriced"],
          "icon-size": 0.72,
          "icon-allow-overlap": false,
          "icon-padding": 2,
        },
      });

      map.on("click", "station-pumps", (event) => {
        const id = Number(event.features?.[0]?.properties?.id);
        const station = stationsRef.current.find((item) => item.id === id);
        if (station) onSelectRef.current(station);
      });
      map.on("click", "station-clusters", async (event) => {
        const feature = event.features?.[0];
        const clusterId = Number(feature?.properties?.cluster_id);
        const coordinates = feature?.geometry.type === "Point" ? feature.geometry.coordinates : null;
        const source = map.getSource(STATION_SOURCE) as maplibregl.GeoJSONSource;
        if (!coordinates || !Number.isFinite(clusterId)) return;
        const nextZoom = await source.getClusterExpansionZoom(clusterId);
        map.easeTo({ center: coordinates as [number, number], zoom: nextZoom });
      });
      for (const layer of ["station-pumps", "station-clusters"]) {
        map.on("mouseenter", layer, () => {
          map.getCanvas().style.cursor = "pointer";
        });
        map.on("mouseleave", layer, () => {
          map.getCanvas().style.cursor = "";
        });
      }
    });
    requestAnimationFrame(resize);
    window.addEventListener("resize", resize);
    const ro = new ResizeObserver(resize);
    ro.observe(el);

    mapRef.current = map;
    return () => {
      window.removeEventListener("resize", resize);
      ro.disconnect();
      userMarkerRef.current?.remove();
      userMarkerRef.current = null;
      map.remove();
      mapRef.current = null;
    };
  }, []);

  // Fly when Locate me is pressed (flyToken bumps)
  useEffect(() => {
    const map = mapRef.current;
    if (!map || flyToken === 0) return;
    suppressMoveRef.current = true;
    map.flyTo({
      center,
      zoom,
      essential: true,
      duration: 1200,
      curve: 1.2,
    });
    const t = window.setTimeout(() => {
      suppressMoveRef.current = false;
    }, 1300);
    return () => window.clearTimeout(t);
  }, [flyToken, center, zoom]);

  // Keep user location marker live
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (!userLocation) {
      userMarkerRef.current?.remove();
      userMarkerRef.current = null;
      return;
    }

    if (!userMarkerRef.current) {
      const wrap = document.createElement("div");
      wrap.className = "user-loc";
      wrap.innerHTML = `
        <span class="user-loc-ring"></span>
        <span class="user-loc-dot" title="You are here"></span>
      `;
      userMarkerRef.current = new maplibregl.Marker({ element: wrap, anchor: "center" })
        .setLngLat([userLocation.lon, userLocation.lat])
        .addTo(map);
    } else {
      userMarkerRef.current.setLngLat([userLocation.lon, userLocation.lat]);
    }

    const ring = userMarkerRef.current.getElement().querySelector(".user-loc-ring") as HTMLElement | null;
    if (ring && userLocation.accuracy) {
      // Visual hint only — not true ground meters at all zooms
      const px = Math.min(80, Math.max(28, userLocation.accuracy / 3));
      ring.style.width = `${px}px`;
      ring.style.height = `${px}px`;
    }
  }, [userLocation]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const source = map.getSource(STATION_SOURCE) as maplibregl.GeoJSONSource | undefined;
    source?.setData(stationData(stations, selectedId));
  }, [stations, selectedId]);

  return (
    <div
      ref={containerRef}
      role="region"
      aria-label="Interactive map of nearby fuel stations"
      className="gas-map"
      style={{ position: "absolute", inset: 0, zIndex: 0 }}
    />
  );
}