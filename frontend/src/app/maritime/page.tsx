"use client";

import { useEffect, useState, useCallback } from "react";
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

interface VesselData {
  name: string;
  mmsi: string;
  lat: number;
  lon: number;
  speed: number;
  course: number;
  ship_type: string;
  flag: string;
}

function parseVessel(signal: Signal): VesselData {
  const raw = signal.raw_data ?? {};
  return {
    name: String(raw.name ?? raw.vessel_name ?? "Unknown"),
    mmsi: String(raw.mmsi ?? "—"),
    lat: signal.lat!,
    lon: signal.lon!,
    speed: Number(raw.speed_kts ?? raw.speed ?? 0),
    course: Number(raw.course_deg ?? raw.course ?? 0),
    ship_type: String(raw.ship_type ?? "Unknown"),
    flag: String(raw.flag_country ?? raw.flag ?? "—"),
  };
}

export default function MaritimePage() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [vessels, setVessels] = useState<VesselData[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchVessels = useCallback(() => {
    getSignals({ module: "maritime" })
      .then((sigs) => {
        const located = sigs.filter((s) => s.lat != null && s.lon != null);
        setSignals(located);
        setVessels(located.map(parseVessel));
        setLastUpdated(new Date());
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchVessels();
    const interval = setInterval(fetchVessels, 15000);
    return () => clearInterval(interval);
  }, [fetchVessels]);

  const markers = signals.map((s) => ({
    lat: s.lat!,
    lon: s.lon!,
    label: s.summary,
    severity: s.severity,
    module: s.module,
  }));

  const anomalyCount = signals.filter((s) => s.severity >= 4).length;
  const alertCount = signals.filter((s) => s.severity >= 3).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold">Maritime Vessel Tracking</h1>
        <p className="text-sm text-gray-400 mt-1">
          AIS monitoring, vessel movements, and maritime anomaly detection
        </p>
      </div>

      {/* Stats Bar */}
      <div className="grid grid-cols-3 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Vessels Tracked</p>
          <p className="text-3xl font-bold mt-1 text-blue-400">{vessels.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Anomalies Detected</p>
          <p className="text-3xl font-bold mt-1 text-orange-400">{anomalyCount}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Active Alerts</p>
          <p className="text-3xl font-bold mt-1 text-red-400">{alertCount}</p>
        </div>
      </div>

      {/* Map */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">Vessel Positions</h2>
          <span className="text-xs text-gray-500">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."} — auto-refreshes every 15s
          </span>
        </div>
        <LeafletMap markers={markers} height="400px" />
      </div>

      {/* Vessel Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Vessel Register</h2>
        {vessels.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-gray-500 border-b border-gray-800">
                  <th className="pb-3 pr-4 font-medium">Name</th>
                  <th className="pb-3 pr-4 font-medium">MMSI</th>
                  <th className="pb-3 pr-4 font-medium">Position</th>
                  <th className="pb-3 pr-4 font-medium">Speed (kn)</th>
                  <th className="pb-3 pr-4 font-medium">Course</th>
                  <th className="pb-3 pr-4 font-medium">Ship Type</th>
                  <th className="pb-3 font-medium">Flag</th>
                </tr>
              </thead>
              <tbody>
                {vessels.map((v, i) => (
                  <tr key={i} className="border-b border-gray-800/50 hover:bg-gray-800/30 transition-colors">
                    <td className="py-3 pr-4 text-gray-200 font-medium">{v.name}</td>
                    <td className="py-3 pr-4 text-gray-400 font-mono text-xs">{v.mmsi}</td>
                    <td className="py-3 pr-4 text-gray-400 font-mono text-xs">
                      {v.lat.toFixed(4)}, {v.lon.toFixed(4)}
                    </td>
                    <td className="py-3 pr-4 text-gray-300">{v.speed.toFixed(1)}</td>
                    <td className="py-3 pr-4 text-gray-300">{v.course.toFixed(0)}&deg;</td>
                    <td className="py-3 pr-4 text-gray-400">{v.ship_type}</td>
                    <td className="py-3 text-gray-400">{v.flag}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-gray-500">No vessel data available. Waiting for maritime signals...</p>
        )}
      </div>
    </div>
  );
}
