"use client";

import { useEffect, useState, useCallback } from "react";
import { getAlerts, getSignals, type Alert, type Signal } from "@/lib/api";
import { TIER_COLORS, formatTimeAgo } from "@/lib/utils";

export default function SupplyChainPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [tab, setTab] = useState<"all" | "sanctions" | "alerts">("all");
  const [searchTerm, setSearchTerm] = useState("");

  const fetchData = useCallback(() => {
    getAlerts({ module: "supply_chain" }).then(setAlerts).catch(() => {});
    getSignals({ module: "supply_chain", limit: "200" })
      .then((sigs) => {
        setSignals(sigs);
        setLastUpdated(new Date());
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 120000);
    return () => clearInterval(interval);
  }, [fetchData]);

  // Derived stats
  const sanctionSignals = signals.filter((s) => s.category === "sanctions_list" || s.category?.includes("sanction"));
  const highRiskCount = signals.filter((s) => s.severity >= 4).length;
  const entityCount = new Set(signals.map((s) => String(s.raw_data?.entity_name ?? s.raw_data?.name ?? "")).filter(Boolean)).size;

  // Country/region breakdown from sanctions data
  const countryCounts: Record<string, number> = {};
  signals.forEach((s) => {
    const loc = s.location ?? String(s.raw_data?.country ?? s.raw_data?.region ?? "");
    if (loc) countryCounts[loc] = (countryCounts[loc] || 0) + 1;
  });
  const topCountries = Object.entries(countryCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10);

  // Sector breakdown
  const sectorCounts: Record<string, number> = {};
  signals.forEach((s) => {
    const prog = String(s.raw_data?.programs ?? s.raw_data?.program ?? s.raw_data?.sector ?? "");
    if (prog) {
      prog.split(/[;,]/).forEach((p) => {
        const clean = p.trim();
        if (clean) sectorCounts[clean] = (sectorCounts[clean] || 0) + 1;
      });
    }
  });
  const topSectors = Object.entries(sectorCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8);

  // Filter
  const filteredSignals = (tab === "sanctions" ? sanctionSignals : signals).filter((s) => {
    if (!searchTerm) return true;
    return s.summary.toLowerCase().includes(searchTerm.toLowerCase());
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Supply Chain Risk</h1>
          <p className="text-sm text-gray-400 mt-1">
            Supplier risk scoring, OFAC sanctions cross-reference, geoeconomic threat assessment
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."}
          </span>
          <button onClick={fetchData} className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors">
            Refresh
          </button>
        </div>
      </div>

      {/* Risk Weight Model */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Risk Assessment Model</h2>
        <div className="grid grid-cols-5 gap-3">
          {[
            { label: "Geographic", weight: 30, color: "#3b82f6", desc: "Country risk, political stability" },
            { label: "Concentration", weight: 20, color: "#f97316", desc: "Single-source dependency" },
            { label: "Sanctions", weight: 20, color: "#ef4444", desc: "OFAC SDN, EU, UN lists" },
            { label: "Transit", weight: 15, color: "#8b5cf6", desc: "Shipping route risk" },
            { label: "Reliability", weight: 15, color: "#22c55e", desc: "Historical delivery performance" },
          ].map((w) => (
            <div key={w.label} className="bg-gray-800/50 rounded-lg p-3">
              <div className="flex items-center justify-between mb-1">
                <p className="text-xs text-gray-400">{w.label}</p>
                <p className="text-lg font-bold" style={{ color: w.color }}>{w.weight}%</p>
              </div>
              <div className="w-full h-1.5 bg-gray-700 rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${w.weight * 3.33}%`, backgroundColor: w.color }} />
              </div>
              <p className="text-[9px] text-gray-600 mt-1">{w.desc}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-5 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Signals</p>
          <p className="text-3xl font-bold mt-1 text-blue-400">{signals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Sanctioned Entities</p>
          <p className="text-3xl font-bold mt-1 text-red-400">{sanctionSignals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Unique Entities</p>
          <p className="text-3xl font-bold mt-1 text-cyan-400">{entityCount}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">High Risk</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{highRiskCount}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Active Alerts</p>
          <p className="text-3xl font-bold mt-1 text-orange-400">{alerts.length}</p>
        </div>
      </div>

      {/* Country + Sector Breakdown */}
      <div className="grid grid-cols-2 gap-4">
        {/* Geographic Risk */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Geographic Exposure</h2>
          {topCountries.length > 0 ? (
            <div className="space-y-2">
              {topCountries.map(([country, count]) => {
                const isHighRisk = ["Iran", "Russia", "North Korea", "Syria", "Cuba", "Belarus", "Venezuela"].some(
                  (c) => country.toLowerCase().includes(c.toLowerCase())
                );
                return (
                  <div key={country} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                    <span className={`text-xs ${isHighRisk ? "text-red-400 font-medium" : "text-gray-300"}`}>{country}</span>
                    <div className="flex items-center gap-2">
                      {isHighRisk && (
                        <span className="text-[9px] px-1 py-0.5 rounded bg-red-500/20 text-red-400">HIGH RISK</span>
                      )}
                      <span className="text-xs font-mono text-gray-500">{count}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="text-xs text-gray-500">OFAC SDN feed populates geographic exposure data automatically</p>
          )}
        </div>

        {/* Sanctions Programs / Sectors */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Sanctions Programs</h2>
          {topSectors.length > 0 ? (
            <div className="space-y-2">
              {topSectors.map(([sector, count]) => (
                <div key={sector} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                  <span className="text-xs text-gray-300 font-mono">{sector}</span>
                  <span className="text-xs font-mono text-gray-500">{count}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-500">Program breakdown appears when OFAC data loads</p>
          )}
        </div>
      </div>

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Supply Chain Alerts ({alerts.length})</h2>
          <div className="space-y-2">
            {alerts.map((a) => (
              <div key={a.id} className="flex items-center gap-4 bg-gray-800/50 rounded-lg px-4 py-3">
                <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: TIER_COLORS[a.risk_tier] }} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200">{a.description}</p>
                  <p className="text-xs text-gray-500">{a.alert_type}</p>
                </div>
                <span className="font-mono text-sm" style={{ color: TIER_COLORS[a.risk_tier] }}>{a.risk_score.toFixed(0)}</span>
                <span className="text-xs text-gray-500">{formatTimeAgo(a.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab Bar + Search */}
      <div className="flex items-center gap-4">
        <div className="flex gap-1">
          {([["all", "All Signals"], ["sanctions", "Sanctions Only"], ["alerts", "Alerts View"]] as const).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`text-xs px-3 py-1.5 rounded transition-colors ${
                tab === key
                  ? "bg-red-500/20 text-red-400 border border-red-500/30"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700 border border-transparent"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <input
          type="text"
          placeholder="Search entities, countries, programs..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-1.5 text-xs text-gray-300 placeholder-gray-500 focus:outline-none focus:border-red-500/50"
        />
      </div>

      {/* Signal Feed */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
          Signal Feed ({filteredSignals.length})
        </h2>
        {filteredSignals.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p>No supply chain signals yet</p>
            <p className="text-sm mt-1">OFAC SDN feed runs daily (no API key needed) and populates sanctions data</p>
          </div>
        ) : (
          <div className="space-y-2 max-h-[500px] overflow-y-auto">
            {filteredSignals.map((s) => {
              const isSanction = s.category?.includes("sanction");
              return (
                <div key={s.id} className="bg-gray-800/50 rounded-lg px-4 py-3 hover:bg-gray-800/70 transition-colors">
                  <div className="flex items-start gap-3">
                    <span className={`flex-shrink-0 mt-0.5 px-1.5 py-0.5 rounded text-[9px] font-bold ${
                      isSanction ? "bg-red-500/20 text-red-400" : "bg-blue-500/20 text-blue-400"
                    }`}>
                      {isSanction ? "SDN" : s.category ?? "supply"}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-gray-200">{s.summary}</p>
                      <div className="flex items-center gap-3 mt-1 text-[10px] text-gray-500">
                        <span>{formatTimeAgo(s.timestamp)}</span>
                        {s.location && <span className="text-cyan-400">{s.location}</span>}
                        {s.raw_data?.programs ? <span className="text-red-400">{String(s.raw_data.programs)}</span> : null}
                      </div>
                    </div>
                    <span className={`w-2 h-2 rounded-full flex-shrink-0 mt-1.5 ${
                      s.severity >= 4 ? "bg-red-500" :
                      s.severity >= 3 ? "bg-orange-500" :
                      s.severity >= 2 ? "bg-yellow-500" : "bg-gray-600"
                    }`} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
