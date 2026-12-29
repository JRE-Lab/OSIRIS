"use client";

import { useEffect, useState } from "react";
import { getWmdFacilities, getWmdIndicators, getSignals, type WmdFacility, type WmdIndicator, type Signal } from "@/lib/api";
import { SEVERITY_COLORS, formatTimeAgo } from "@/lib/utils";

const FACILITY_TYPES = ["nuclear", "chemical", "biological", "missile", "dual_use"];
const THREAT_COLORS: Record<string, string> = {
  routine: "#22c55e",
  elevated: "#eab308",
  high: "#f97316",
  imminent: "#ef4444",
};
const STATUS_LABELS: Record<string, string> = {
  suspected: "Suspected",
  confirmed: "Confirmed",
  active: "Active",
  dismantled: "Dismantled",
};

export default function WmdPage() {
  const [facilities, setFacilities] = useState<WmdFacility[]>([]);
  const [indicators, setIndicators] = useState<WmdIndicator[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [selectedFacility, setSelectedFacility] = useState<number | null>(null);

  useEffect(() => {
    getWmdFacilities().then(setFacilities).catch(() => {});
    getWmdIndicators().then(setIndicators).catch(() => {});
    getSignals({ module: "wmd", limit: "50" }).then(setSignals).catch(() => {});
    const interval = setInterval(() => {
      getWmdFacilities().then(setFacilities).catch(() => {});
      getWmdIndicators().then(setIndicators).catch(() => {});
      getSignals({ module: "wmd", limit: "50" }).then(setSignals).catch(() => {});
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  const filteredIndicators = selectedFacility
    ? indicators.filter((i) => i.facility_id === selectedFacility)
    : indicators;

  // Aggregate stats
  const byType: Record<string, number> = {};
  for (const f of facilities) {
    byType[f.facility_type] = (byType[f.facility_type] || 0) + 1;
  }
  const highThreatCount = facilities.filter((f) => f.threat_level === "high" || f.threat_level === "imminent").length;
  const activeIndicators = indicators.filter((i) => i.status === "new").length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">WMD / CBRNE Proliferation</h1>
        <p className="text-sm text-gray-400 mt-1">
          Weapons of Mass Destruction proliferation tracking, facility monitoring, and I&W indicators
        </p>
        <p className="text-xs text-violet-300 mt-2">Sites, scores and indicators here are fictional sample data. News items come from live feeds unless marked [SAMPLE].</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Monitored Facilities</p>
          <p className="text-3xl font-bold mt-1">{facilities.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">High/Imminent Threat</p>
          <p className="text-3xl font-bold mt-1" style={{ color: highThreatCount > 0 ? "#ef4444" : "#22c55e" }}>
            {highThreatCount}
          </p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Active I&W Indicators</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{activeIndicators}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Facility Types</p>
          <div className="flex flex-wrap gap-1 mt-2">
            {FACILITY_TYPES.map((t) => (
              <span key={t} className="text-xs bg-gray-800 text-gray-400 px-2 py-0.5 rounded">
                {t.replace("_", " ")}: {byType[t] || 0}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Facility Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Monitored Facilities</h2>
        {facilities.length === 0 ? (
          <p className="text-sm text-gray-500">No facilities being monitored. Add facilities via the API or feed ingestion.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-gray-500 border-b border-gray-800">
                  <th className="pb-2 pr-4">Facility</th>
                  <th className="pb-2 pr-4">Type</th>
                  <th className="pb-2 pr-4">Country</th>
                  <th className="pb-2 pr-4">Status</th>
                  <th className="pb-2 pr-4">Threat</th>
                  <th className="pb-2 pr-4">Risk Score</th>
                  <th className="pb-2">Last Activity</th>
                </tr>
              </thead>
              <tbody>
                {facilities.map((f) => (
                  <tr
                    key={f.id}
                    className={`border-b border-gray-800/50 cursor-pointer hover:bg-gray-800/30 ${selectedFacility === f.id ? "bg-gray-800/50" : ""}`}
                    onClick={() => setSelectedFacility(selectedFacility === f.id ? null : f.id)}
                  >
                    <td className="py-2 pr-4 text-gray-200 font-medium">{f.name}</td>
                    <td className="py-2 pr-4">
                      <span className="text-xs bg-gray-800 text-gray-400 px-2 py-0.5 rounded">
                        {f.facility_type.replace("_", " ")}
                      </span>
                    </td>
                    <td className="py-2 pr-4 text-gray-400">{f.country}</td>
                    <td className="py-2 pr-4">
                      <span className="text-xs">{STATUS_LABELS[f.status] || f.status}</span>
                    </td>
                    <td className="py-2 pr-4">
                      <span
                        className="text-xs font-medium uppercase"
                        style={{ color: THREAT_COLORS[f.threat_level] || "#6b7280" }}
                      >
                        {f.threat_level}
                      </span>
                    </td>
                    <td className="py-2 pr-4">
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1.5 bg-gray-800 rounded-full overflow-hidden">
                          <div
                            className="h-full rounded-full"
                            style={{
                              width: `${f.risk_score}%`,
                              backgroundColor: f.risk_score >= 75 ? "#ef4444" : f.risk_score >= 50 ? "#f97316" : f.risk_score >= 25 ? "#eab308" : "#22c55e",
                            }}
                          />
                        </div>
                        <span className="text-xs text-gray-400">{f.risk_score.toFixed(0)}</span>
                      </div>
                    </td>
                    <td className="py-2 text-gray-500 text-xs">
                      {f.last_activity ? formatTimeAgo(f.last_activity) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid grid-cols-2 gap-4">
        {/* I&W Indicators */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
            I&W Indicators {selectedFacility ? `(Facility #${selectedFacility})` : "(All)"}
          </h2>
          {filteredIndicators.length === 0 ? (
            <p className="text-sm text-gray-500">No indicators detected yet.</p>
          ) : (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {filteredIndicators.map((ind) => (
                <div key={ind.id} className="bg-gray-800/50 rounded-lg px-4 py-3">
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-xs font-medium text-amber-400 uppercase">{ind.indicator_type}</span>
                      <span className="text-xs text-gray-600 ml-2">{ind.facility_type.replace("_", " ")}</span>
                      <p className="text-sm text-gray-200 mt-1">{ind.description}</p>
                    </div>
                    <div className="text-right flex-shrink-0 ml-3">
                      <span className="text-xs" style={{ color: SEVERITY_COLORS[ind.severity] }}>
                        Sev {ind.severity}
                      </span>
                      <p className="text-xs text-gray-500">{(ind.confidence * 100).toFixed(0)}% conf</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                    {ind.country && <span>{ind.country}</span>}
                    <span>{ind.status}</span>
                    <span>{formatTimeAgo(ind.detected_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Signal Feed */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">WMD Signal Feed</h2>
          {signals.length === 0 ? (
            <p className="text-sm text-gray-500">No WMD-related signals. Feeds are collecting data...</p>
          ) : (
            <div className="space-y-2 max-h-80 overflow-y-auto">
              {signals.map((sig) => (
                <div key={sig.id} className="flex items-start gap-3 bg-gray-800/50 rounded-lg px-4 py-3">
                  <span className="w-2 h-2 mt-1.5 rounded-full flex-shrink-0" style={{ backgroundColor: SEVERITY_COLORS[sig.severity] }} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-200">{sig.summary}</p>
                    <p className="text-xs text-gray-500 mt-0.5">
                      {sig.category} &middot; Severity {sig.severity} &middot; {sig.location || "Global"}
                    </p>
                  </div>
                  <span className="text-xs text-gray-500 flex-shrink-0">{formatTimeAgo(sig.timestamp)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
