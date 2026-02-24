"use client";

import { useEffect, useState, useCallback } from "react";
import { getAlerts, getSignals, type Alert, type Signal } from "@/lib/api";
import { TIER_COLORS, formatTimeAgo } from "@/lib/utils";

const SEVERITY_COLORS: Record<string, string> = {
  "4": "#ef4444",
  "3": "#f97316",
  "2": "#eab308",
  "1": "#64748b",
};

export default function FinintPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [tab, setTab] = useState<"sanctions" | "alerts" | "all">("all");

  const fetchData = useCallback(() => {
    getAlerts({ module: "finint" }).then(setAlerts).catch(() => {});
    getSignals({ module: "finint", limit: "200" })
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
  const sanctionSignals = signals.filter((s) => s.category === "sanctions" || s.category === "sanctioned_entity" || s.category === "sanctions_update");
  const sanctionedEntities = signals.filter((s) => s.category === "sanctioned_entity");
  const highRisk = sanctionSignals.filter((s) => s.severity >= 4);
  const sdgtCount = sanctionedEntities.filter((s) => {
    const prog = String(s.raw_data?.programs ?? "");
    return prog.includes("SDGT") || prog.includes("CYBER2") || prog.includes("DPRK");
  }).length;

  // Alert type breakdown
  const alertTypes = alerts.reduce((acc, a) => {
    acc[a.alert_type] = (acc[a.alert_type] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  // Program breakdown from sanctions signals
  const programCounts: Record<string, number> = {};
  sanctionedEntities.forEach((s) => {
    const programs = String(s.raw_data?.programs ?? s.raw_data?.program ?? "");
    programs.split(/[;,]/).forEach((p) => {
      const clean = p.trim();
      if (clean) programCounts[clean] = (programCounts[clean] || 0) + 1;
    });
  });
  const topPrograms = Object.entries(programCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8);

  // Entity type breakdown
  const entityTypes: Record<string, number> = {};
  sanctionedEntities.forEach((s) => {
    const t = String(s.raw_data?.entity_type ?? s.raw_data?.sdn_type ?? "unknown");
    entityTypes[t] = (entityTypes[t] || 0) + 1;
  });

  // Tab filtering
  const filteredSignals = tab === "sanctions" ? sanctionSignals : signals;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Financial Intelligence</h1>
          <p className="text-sm text-gray-400 mt-1">
            OFAC sanctions monitoring, transaction analysis, AML detection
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

      {/* Stats */}
      <div className="grid grid-cols-5 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Signals</p>
          <p className="text-3xl font-bold mt-1 text-blue-400">{signals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Sanctioned Entities</p>
          <p className="text-3xl font-bold mt-1 text-red-400">{sanctionedEntities.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">High Risk (SDGT/CYBER)</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{sdgtCount}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Active Alerts</p>
          <p className="text-3xl font-bold mt-1 text-orange-400">{alerts.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Critical Hits</p>
          <p className="text-3xl font-bold mt-1 text-red-500">{highRisk.length}</p>
        </div>
      </div>

      {/* Sanctions Program Breakdown + Entity Types */}
      <div className="grid grid-cols-2 gap-4">
        {/* Programs */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Sanctions Programs</h2>
          {topPrograms.length > 0 ? (
            <div className="space-y-2">
              {topPrograms.map(([prog, count]) => {
                const isHighRisk = ["SDGT", "CYBER2", "DPRK", "IRAN", "SYRIA"].some((t) => prog.includes(t));
                return (
                  <div key={prog} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                    <span className={`text-xs font-mono ${isHighRisk ? "text-red-400" : "text-gray-300"}`}>{prog}</span>
                    <span className="text-xs font-mono text-gray-500">{count}</span>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="text-xs text-gray-500">OFAC SDN feed will populate sanctions programs automatically</p>
          )}
        </div>

        {/* Entity Type Breakdown */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Entity Types</h2>
          {Object.keys(entityTypes).length > 0 ? (
            <div className="space-y-2">
              {Object.entries(entityTypes).sort((a, b) => b[1] - a[1]).map(([type, count]) => (
                <div key={type} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                  <span className="text-xs text-gray-300 capitalize">{type}</span>
                  <span className="text-xs font-mono text-gray-500">{count}</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-500">Entity type breakdown appears when OFAC data loads</p>
          )}
        </div>
      </div>

      {/* Detection Stats (alert types) */}
      {Object.keys(alertTypes).length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Detection Breakdown</h2>
          <div className="grid grid-cols-4 gap-3">
            {Object.entries(alertTypes).sort((a, b) => b[1] - a[1]).map(([type, count]) => (
              <div key={type} className="bg-gray-800/50 rounded-lg px-4 py-3 text-center">
                <p className="text-xs text-gray-500 capitalize">{type.replace(/_/g, " ")}</p>
                <p className="text-2xl font-bold mt-1 text-amber-400">{count}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab Bar */}
      <div className="flex gap-1">
        {([["all", "All Signals"], ["sanctions", "Sanctions Only"], ["alerts", "Alerts"]] as const).map(([key, label]) => (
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

      {/* Signals / Alerts Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        {tab === "alerts" ? (
          <>
            <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Financial Alerts ({alerts.length})</h2>
            {alerts.length === 0 ? (
              <p className="text-sm text-gray-500">No financial alerts yet. OFAC and transaction feeds generate alerts automatically.</p>
            ) : (
              <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
                <table className="w-full text-sm">
                  <thead className="sticky top-0 bg-gray-900">
                    <tr className="text-gray-500 text-xs uppercase">
                      <th className="text-left pb-3">Type</th>
                      <th className="text-left pb-3">Description</th>
                      <th className="text-right pb-3">Risk</th>
                      <th className="text-right pb-3">Tier</th>
                      <th className="text-right pb-3">Time</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-800">
                    {alerts.map((a) => (
                      <tr key={a.id} className="hover:bg-gray-800/50">
                        <td className="py-2 text-gray-300 text-xs">{a.alert_type}</td>
                        <td className="py-2 text-gray-400 max-w-md truncate text-xs">{a.description}</td>
                        <td className="py-2 text-right font-mono text-xs" style={{ color: TIER_COLORS[a.risk_tier] }}>{a.risk_score}</td>
                        <td className="py-2 text-right capitalize text-xs" style={{ color: TIER_COLORS[a.risk_tier] }}>{a.risk_tier}</td>
                        <td className="py-2 text-right text-gray-500 text-xs">{formatTimeAgo(a.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        ) : (
          <>
            <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
              {tab === "sanctions" ? "Sanctions" : "Financial"} Signals ({filteredSignals.length})
            </h2>
            {filteredSignals.length === 0 ? (
              <p className="text-sm text-gray-500">No signals yet. OFAC SDN feed runs daily (no API key needed).</p>
            ) : (
              <div className="space-y-2 max-h-[500px] overflow-y-auto">
                {filteredSignals.map((s) => {
                  const isSanction = s.category?.includes("sanction");
                  return (
                    <div key={s.id} className="bg-gray-800/50 rounded-lg px-4 py-3 hover:bg-gray-800/70 transition-colors">
                      <div className="flex items-start gap-3">
                        <span className={`flex-shrink-0 mt-1 px-1.5 py-0.5 rounded text-[9px] font-bold ${
                          isSanction ? "bg-red-500/20 text-red-400" : "bg-blue-500/20 text-blue-400"
                        }`}>
                          {isSanction ? "SDN" : s.category ?? "finint"}
                        </span>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm text-gray-200">{s.summary}</p>
                          <div className="flex items-center gap-3 mt-1 text-[10px] text-gray-500">
                            <span>{formatTimeAgo(s.timestamp)}</span>
                            {s.raw_data?.programs ? <span className="text-red-400">{String(s.raw_data.programs)}</span> : null}
                            {s.raw_data?.entity_type ? <span className="capitalize">{String(s.raw_data.entity_type)}</span> : null}
                          </div>
                        </div>
                        <span className="w-2 h-2 rounded-full flex-shrink-0 mt-1.5" style={{
                          backgroundColor: SEVERITY_COLORS[String(s.severity)] ?? "#64748b"
                        }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
