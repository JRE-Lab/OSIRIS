"use client";

import { useEffect, useRef, useState } from "react";

interface MapMarker {
  lat: number;
  lon: number;
  label?: string;
  severity?: number;
  module?: string;
}

interface LeafletMapProps {
  markers?: MapMarker[];
  center?: [number, number];
  zoom?: number;
  height?: string;
  onMapClick?: (lat: number, lon: number) => void;
}

const SEVERITY_COLORS: Record<number, string> = {
  1: "#64748b",
  2: "#eab308",
  3: "#f97316",
  4: "#ef4444",
  5: "#dc2626",
};

const LEAFLET_CSS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";

function ensureLeafletCSS(): Promise<void> {
  return new Promise((resolve) => {
    if (document.querySelector(`link[href="${LEAFLET_CSS}"]`)) {
      resolve();
      return;
    }
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = LEAFLET_CSS;
    link.onload = () => resolve();
    link.onerror = () => resolve(); // still try even if CSS fails
    document.head.appendChild(link);
  });
}

export default function LeafletMap({
  markers = [],
  center = [20, 0],
  zoom = 2,
  height = "400px",
  onMapClick,
}: LeafletMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<L.Map | null>(null);
  const markersLayer = useRef<L.LayerGroup | null>(null);
  const [ready, setReady] = useState(false);

  // Load Leaflet CSS from CDN first, then init map
  useEffect(() => {
    let cancelled = false;

    async function init() {
      // 1. Inject Leaflet CSS into <head> and wait for it
      await ensureLeafletCSS();

      // 2. Dynamically import Leaflet (avoids SSR window issues)
      const L = (await import("leaflet")).default;

      if (cancelled || !mapRef.current || mapInstance.current) return;

      // 3. Fix default marker icons
      delete (L.Icon.Default.prototype as unknown as Record<string, unknown>)._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
        iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
        shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
      });

      // 4. Create map
      const map = L.map(mapRef.current, {
        center,
        zoom,
        zoomControl: true,
        attributionControl: false,
      });

      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        className: "dark-tiles",
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(map);

      L.control.attribution({ position: "bottomright" }).addTo(map);

      markersLayer.current = L.layerGroup().addTo(map);

      if (onMapClick) {
        map.on("click", (e: L.LeafletMouseEvent) => {
          onMapClick(e.latlng.lat, e.latlng.lng);
        });
      }

      mapInstance.current = map;
      setReady(true);

      // Force resize after mount to fix tile rendering
      setTimeout(() => map.invalidateSize(), 200);
    }

    init();

    return () => {
      cancelled = true;
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
        markersLayer.current = null;
      }
    };
  }, []);

  // Update markers when they change
  useEffect(() => {
    if (!markersLayer.current || !ready) return;

    // Dynamically import L again for marker creation
    import("leaflet").then(({ default: L }) => {
      if (!markersLayer.current) return;
      markersLayer.current.clearLayers();

      for (const m of markers) {
        const color = SEVERITY_COLORS[m.severity ?? 1] ?? "#64748b";
        const circle = L.circleMarker([m.lat, m.lon], {
          radius: 6 + (m.severity ?? 1) * 2,
          fillColor: color,
          color: color,
          weight: 1,
          opacity: 0.8,
          fillOpacity: 0.6,
        });

        if (m.label) {
          circle.bindPopup(
            `<div style="color:#000;font-size:12px;">
              <strong>${m.label}</strong><br/>
              ${m.module ? `Module: ${m.module}<br/>` : ""}
              Severity: ${m.severity ?? 1}/5<br/>
              ${m.lat.toFixed(4)}, ${m.lon.toFixed(4)}
            </div>`
          );
        }
        markersLayer.current!.addLayer(circle);
      }
    });
  }, [markers, ready]);

  return (
    <div
      ref={mapRef}
      style={{ height, width: "100%", borderRadius: "0.75rem", overflow: "hidden", background: "#111827" }}
    />
  );
}
