"use client";

import { useEffect, useState } from "react";
import { getSignals, type Signal } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

const BANDS = [
  { range: "87.5–108 MHz", service: "FM Broadcast", color: "#22c55e" },
  { range: "108–137 MHz", service: "Airband (AM)", color: "#3b82f6" },
  { range: "144–148 MHz", service: "Amateur Radio", color: "#eab308" },
  { range: "156–162 MHz", service: "Marine VHF", color: "#06b6d4" },
  { range: "162.4–162.55 MHz", service: "NOAA Weather", color: "#14b8a6" },
  { range: "225–400 MHz", service: "Military Air", color: "#ef4444" },
  { range: "1090 MHz", service: "ADS-B", color: "#8b5cf6" },
];

export default function SigintPage() {
  const [signals, setSignals] = useState<Signal[]>([]);

  useEffect(() => {
    getSignals({ module: "sigint", limit: "100" }).then(setSignals).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">SIGINT Radio Analysis</h1>
        <p className="text-sm text-gray-400 mt-1">Radio intercept logging, service band detection, ADS-B/AIS correlation</p>
      </div>

      {/* Band Reference */}
      <div className="grid grid-cols-7 gap-2">
        {BANDS.map((b) => (
          <div key={b.service} className="bg-gray-900 border border-gray-800 rounded-lg p-2 text-center">
            <p className="text-[10px] text-gray-500">{b.range}</p>
            <p className="text-xs font-medium mt-0.5" style={{ color: b.color }}>{b.service}</p>
          </div>
        ))}
      </div>

      {/* Waterfall Placeholder */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 min-h-[200px] flex items-center justify-center">
        <div className="text-center text-gray-500">
          <p className="text-lg">Frequency Waterfall Display</p>
          <p className="text-sm mt-1">Enable RTL-SDR in settings for live spectrum visualization</p>
        </div>
      </div>

      {/* Intercept Log */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Intercept Log</h2>
        {signals.length === 0 ? (
          <p className="text-sm text-gray-500">No intercepts logged. Import CSV or enable SDR capture.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 text-xs uppercase">
                <th className="text-left pb-2">Time</th>
                <th className="text-left pb-2">Freq (MHz)</th>
                <th className="text-left pb-2">Service</th>
                <th className="text-left pb-2">Class</th>
                <th className="text-left pb-2">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {signals.map((s) => (
                <tr key={s.id}>
                  <td className="py-2 text-gray-400">{formatTimeAgo(s.timestamp)}</td>
                  <td className="py-2 text-gray-300 font-mono">{String(s.raw_data?.frequency_mhz ?? "—")}</td>
                  <td className="py-2 text-gray-300">{s.category}</td>
                  <td className="py-2 text-gray-400">{String(s.raw_data?.classification ?? "—")}</td>
                  <td className="py-2 text-gray-500 truncate max-w-xs">{s.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
