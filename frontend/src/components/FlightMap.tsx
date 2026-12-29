"use client";

import { useEffect, useRef, useState } from "react";

export interface FlightMarker {
  callsign: string;
  icao24: string;
  origin_country: string;
  lat: number;
  lon: number;
  altitude_ft: number;
  velocity_kts: number;
  heading_deg: number;
  on_ground: boolean;
  airline?: string;
  origin_airport?: string;
  dest_airport?: string;
  feed_source?: string;
}

interface FlightMapProps {
  flights: FlightMarker[];
  center?: [number, number];
  zoom?: number;
  height?: string;
  selectedCallsign?: string | null;
  onFlightClick?: (flight: FlightMarker) => void;
}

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
    link.onerror = () => resolve();
    document.head.appendChild(link);
  });
}

/** Altitude-based color: ground=yellow, low=green, mid=cyan, high=blue, very-high=purple */
function altitudeColor(alt_ft: number, on_ground: boolean): string {
  if (on_ground) return "#eab308";
  if (alt_ft < 10000) return "#22c55e";
  if (alt_ft < 25000) return "#06b6d4";
  if (alt_ft < 35000) return "#3b82f6";
  return "#8b5cf6";
}

/** Project a point forward from lat/lon by distance_km along heading_deg */
function projectPoint(
  lat: number,
  lon: number,
  heading_deg: number,
  distance_km: number
): [number, number] {
  const R = 6371; // Earth radius km
  const d = distance_km / R;
  const brng = (heading_deg * Math.PI) / 180;
  const lat1 = (lat * Math.PI) / 180;
  const lon1 = (lon * Math.PI) / 180;

  const lat2 = Math.asin(
    Math.sin(lat1) * Math.cos(d) + Math.cos(lat1) * Math.sin(d) * Math.cos(brng)
  );
  const lon2 =
    lon1 +
    Math.atan2(
      Math.sin(brng) * Math.sin(d) * Math.cos(lat1),
      Math.cos(d) - Math.sin(lat1) * Math.sin(lat2)
    );

  return [(lat2 * 180) / Math.PI, (lon2 * 180) / Math.PI];
}

/** SVG plane icon pointing UP (will be rotated via CSS) */
function planeIconSvg(color: string): string {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" viewBox="0 0 24 24" fill="${color}" stroke="#000" stroke-width="0.5">
    <path d="M12 2 L10 8 L4 10 L4 12 L10 11 L10 16 L7 18 L7 20 L12 19 L17 20 L17 18 L14 16 L14 11 L20 12 L20 10 L14 8 Z"/>
  </svg>`;
}

export default function FlightMap({
  flights,
  center = [35, -40],
  zoom = 3,
  height = "600px",
  selectedCallsign,
  onFlightClick,
}: FlightMapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstance = useRef<L.Map | null>(null);
  const flightLayer = useRef<L.LayerGroup | null>(null);
  const pathLayer = useRef<L.LayerGroup | null>(null);
  const [ready, setReady] = useState(false);

  // Initialize map
  useEffect(() => {
    let cancelled = false;

    async function init() {
      await ensureLeafletCSS();
      const L = (await import("leaflet")).default;

      if (cancelled || !mapRef.current || mapInstance.current) return;

      const map = L.map(mapRef.current, {
        center,
        zoom,
        zoomControl: true,
        attributionControl: true,
      });

      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        className: "dark-tiles",
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }).addTo(map);

      pathLayer.current = L.layerGroup().addTo(map);
      flightLayer.current = L.layerGroup().addTo(map);

      mapInstance.current = map;
      setReady(true);
      setTimeout(() => map.invalidateSize(), 200);
    }

    init();

    return () => {
      cancelled = true;
      if (mapInstance.current) {
        mapInstance.current.remove();
        mapInstance.current = null;
        flightLayer.current = null;
        pathLayer.current = null;
      }
    };
  }, []);

  // Update flight markers and paths
  useEffect(() => {
    if (!flightLayer.current || !pathLayer.current || !ready) return;

    import("leaflet").then(({ default: L }) => {
      if (!flightLayer.current || !pathLayer.current) return;

      flightLayer.current.clearLayers();
      pathLayer.current.clearLayers();

      for (const f of flights) {
        if (!f.lat || !f.lon) continue;

        const color = altitudeColor(f.altitude_ft, f.on_ground);
        const isSelected = selectedCallsign === f.callsign;

        // Plane icon rotated by heading
        const icon = L.divIcon({
          html: `<div style="transform: rotate(${f.heading_deg}deg); transform-origin: center center; opacity: ${isSelected ? 1 : 0.85}; filter: ${isSelected ? "drop-shadow(0 0 6px #fff)" : "none"};">${planeIconSvg(color)}</div>`,
          iconSize: [22, 22],
          iconAnchor: [11, 11],
          className: "",
        });

        const marker = L.marker([f.lat, f.lon], { icon });

        // Popup with flight details
        const routeInfo = f.origin_airport && f.dest_airport
          ? `<br/><b>Route:</b> ${f.origin_airport} → ${f.dest_airport}`
          : "";
        const airlineInfo = f.airline ? `<br/><b>Airline:</b> ${f.airline}` : "";
        const sourceTag = f.feed_source === "opensky" ? "World query" : "US query";

        marker.bindPopup(
          `<div style="color:#000;font-size:12px;min-width:180px;">
            <div style="font-size:14px;font-weight:700;margin-bottom:4px;">${f.callsign || f.icao24}</div>
            <b>ICAO24:</b> ${f.icao24}<br/>
            <b>Country:</b> ${f.origin_country}${airlineInfo}${routeInfo}<br/>
            <b>Position:</b> ${f.lat.toFixed(4)}, ${f.lon.toFixed(4)}<br/>
            <b>Altitude:</b> ${f.on_ground ? "On Ground" : f.altitude_ft.toLocaleString() + " ft"}<br/>
            <b>Speed:</b> ${f.velocity_kts.toFixed(0)} kts<br/>
            <b>Heading:</b> ${f.heading_deg.toFixed(0)}&deg;<br/>
            <span style="color:#888;font-size:10px;">${sourceTag}</span>
          </div>`
        );

        marker.on("click", () => {
          if (onFlightClick) onFlightClick(f);
        });

        flightLayer.current!.addLayer(marker);

        // Projected flight path line (30-90km ahead based on speed)
        if (!f.on_ground && f.velocity_kts > 50) {
          const projDist = Math.min(150, Math.max(30, f.velocity_kts * 0.15));
          const [projLat, projLon] = projectPoint(f.lat, f.lon, f.heading_deg, projDist);

          const path = L.polyline(
            [[f.lat, f.lon], [projLat, projLon]],
            {
              color,
              weight: 1.5,
              opacity: 0.4,
              dashArray: "4 6",
            }
          );
          pathLayer.current!.addLayer(path);
        }
      }
    });
  }, [flights, ready, selectedCallsign, onFlightClick]);

  return (
    <div
      ref={mapRef}
      style={{
        height,
        width: "100%",
        borderRadius: "0.75rem",
        overflow: "hidden",
        background: "#111827",
      }}
    />
  );
}
