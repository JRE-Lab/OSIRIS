"use client";

import { useRef, useCallback, useEffect } from "react";
import Globe, { type GlobeMethods } from "react-globe.gl";

interface GlobePoint {
  lat: number;
  lng: number;
  label?: string;
  severity?: number;
  module?: string;
  size?: number;
}

interface GlobeViewProps {
  points?: GlobePoint[];
  heatmapData?: { lat: number; lng: number; weight: number }[];
  onPointClick?: (point: GlobePoint) => void;
  width?: number;
  height?: number;
}

const MODULE_COLORS: Record<string, string> = {
  crisis: "#ff3333",
  actors: "#ff6600",
  social: "#ffcc00",
  finint: "#00ff88",
  orbat: "#00ccaa",
  masint: "#00bbdd",
  supply_chain: "#3388ff",
  sigint: "#6666ff",
  crypto: "#aa55ff",
  disinfo: "#ff44aa",
  geospatial: "#88aacc",
  maritime: "#00aaff",
};

export default function GlobeView({
  points = [],
  heatmapData = [],
  onPointClick,
  width = 600,
  height = 600,
}: GlobeViewProps) {
  const globeRef = useRef<GlobeMethods>(undefined);

  // Set initial camera position and auto-rotate
  useEffect(() => {
    if (globeRef.current) {
      const controls = globeRef.current.controls();
      if (controls) {
        (controls as unknown as { autoRotate: boolean; autoRotateSpeed: number }).autoRotate = true;
        (controls as unknown as { autoRotateSpeed: number }).autoRotateSpeed = 0.4;
      }
      // Point camera at a nice angle
      globeRef.current.pointOfView({ lat: 25, lng: 0, altitude: 2.2 }, 0);
    }
  }, []);

  const pointColor = useCallback(
    (d: object) => {
      const p = d as GlobePoint;
      return MODULE_COLORS[p.module ?? "crisis"] ?? "#ff3333";
    },
    []
  );

  const pointRadius = useCallback(
    (d: object) => {
      const p = d as GlobePoint;
      return 0.25 + (p.severity ?? 1) * 0.12;
    },
    []
  );

  const pointLabel = useCallback(
    (d: object) => {
      const p = d as GlobePoint;
      const color = MODULE_COLORS[p.module ?? "crisis"] ?? "#ff3333";
      return `<div style="background:rgba(10,10,15,0.92);padding:10px 14px;border-radius:8px;color:#e0e0e0;font-size:11px;max-width:280px;border:1px solid rgba(255,255,255,0.08);backdrop-filter:blur(10px);font-family:monospace;">
        <div style="color:#fff;font-weight:bold;font-size:12px;margin-bottom:4px;">${p.label ?? "Signal"}</div>
        <div style="display:flex;gap:8px;align-items:center;">
          <span style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${color};box-shadow:0 0 6px ${color};"></span>
          <span style="color:${color};text-transform:uppercase;font-size:10px;letter-spacing:1px;">${p.module ?? "unknown"}</span>
          <span style="color:#666;">|</span>
          <span style="color:#888;">SEV ${p.severity ?? 1}/5</span>
        </div>
        <div style="color:#555;margin-top:4px;font-size:10px;">${p.lat.toFixed(3)}&deg; ${p.lat >= 0 ? "N" : "S"}, ${p.lng.toFixed(3)}&deg; ${p.lng >= 0 ? "E" : "W"}</div>
      </div>`;
    },
    []
  );

  // Thermal/heat color scale: black → blue → purple → red → orange → yellow → white
  const hexTopColor = useCallback((d: object) => {
    const hex = d as { sumWeight: number };
    const w = Math.min((hex.sumWeight ?? 0) / 8, 1);
    if (w < 0.2) return `rgba(0, 20, 80, 0.7)`;
    if (w < 0.4) return `rgba(80, 0, 120, 0.75)`;
    if (w < 0.6) return `rgba(180, 20, 40, 0.8)`;
    if (w < 0.8) return `rgba(240, 100, 0, 0.85)`;
    return `rgba(255, 200, 50, 0.9)`;
  }, []);

  const hexSideColor = useCallback((d: object) => {
    const hex = d as { sumWeight: number };
    const w = Math.min((hex.sumWeight ?? 0) / 8, 1);
    if (w < 0.2) return `rgba(0, 10, 60, 0.4)`;
    if (w < 0.4) return `rgba(60, 0, 90, 0.45)`;
    if (w < 0.6) return `rgba(140, 10, 30, 0.5)`;
    if (w < 0.8) return `rgba(200, 70, 0, 0.55)`;
    return `rgba(220, 160, 30, 0.6)`;
  }, []);

  const hexAltitude = useCallback((d: object) => {
    const hex = d as { sumWeight: number };
    return Math.min((hex.sumWeight ?? 0) * 0.012, 0.15);
  }, []);

  const handlePointClick = useCallback(
    (d: object) => {
      if (onPointClick) onPointClick(d as GlobePoint);
    },
    [onPointClick]
  );

  return (
    <Globe
      ref={globeRef}
      width={width}
      height={height}
      // Dark monochrome / thermal globe texture
      globeImageUrl="//unpkg.com/three-globe/example/img/earth-dark.jpg"
      bumpImageUrl="//unpkg.com/three-globe/example/img/earth-topology.png"
      backgroundImageUrl="//unpkg.com/three-globe/example/img/night-sky.png"
      backgroundColor="rgba(0,0,0,0)"
      atmosphereColor="#1a3a5c"
      atmosphereAltitude={0.12}
      // Signal points
      pointsData={points}
      pointLat="lat"
      pointLng="lng"
      pointAltitude={0.008}
      pointRadius={pointRadius}
      pointColor={pointColor}
      pointLabel={pointLabel}
      onPointClick={handlePointClick}
      // Heatmap hex bins
      hexBinPointsData={heatmapData.length > 0 ? heatmapData : undefined}
      hexBinPointLat="lat"
      hexBinPointLng="lng"
      hexBinPointWeight="weight"
      hexAltitude={hexAltitude}
      hexBinResolution={3}
      hexTopColor={hexTopColor}
      hexSideColor={hexSideColor}
      hexBinMerge={true}
      animateIn={true}
    />
  );
}
