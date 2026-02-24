"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { getSignals, type Signal } from "@/lib/api";

const LeafletMap = dynamic(() => import("@/components/LeafletMap"), {
  ssr: false,
  loading: () => (
    <div className="bg-gray-900 border border-gray-800 rounded-xl min-h-[400px] flex items-center justify-center">
      <p className="text-gray-500 text-sm">Loading map...</p>
    </div>
  ),
});

export default function GeospatialPage() {
  const [signals, setSignals] = useState<Signal[]>([]);

  useEffect(() => {
    getSignals({ module: "geospatial" })
      .then((sigs) => setSignals(sigs.filter((s) => s.lat != null && s.lon != null)))
      .catch(() => {});
  }, []);

  const markers = signals.map((s) => ({
    lat: s.lat!,
    lon: s.lon!,
    label: s.summary,
    severity: s.severity,
    module: s.module,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Geospatial Change Detection</h1>
        <p className="text-sm text-gray-400 mt-1">Satellite imagery analysis, NDVI differencing, ROI monitoring</p>
      </div>

      {/* Interactive Map */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">Interactive ROI Map</h2>
          <span className="text-xs text-gray-500">{signals.length} geospatial signals</span>
        </div>
        <LeafletMap markers={markers} height="400px" />
        <p className="text-xs mt-3 text-gray-600">
          Supports Sentinel-2 L2A imagery with NIR differencing and NDVI analysis.
          Draw regions of interest on the map to begin monitoring.
        </p>
      </div>

      {/* ROI Management */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Monitored ROIs</h2>
          <p className="text-sm text-gray-500">No regions defined. Use the map to draw an ROI or import a GeoJSON.</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Analysis Settings</h2>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-gray-400">Method</span>
              <span className="text-gray-300">NIR Differencing</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Threshold</span>
              <span className="text-gray-300">150 DN</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">CRS</span>
              <span className="text-gray-300">EPSG:4326</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-400">Resolution</span>
              <span className="text-gray-300">10m (Sentinel-2)</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
