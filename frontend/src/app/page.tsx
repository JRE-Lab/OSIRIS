"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { getDashboard, getSignals, getIntegrationStatus, type DashboardStats, type Signal } from "@/lib/api";
import { useWebSocket } from "@/lib/useWebSocket";
import { MODULE_LABELS, MODULE_COLORS, TIER_COLORS, formatTimeAgo, cn } from "@/lib/utils";

const GlobeView = dynamic(() => import("@/components/GlobeView"), {
  ssr: false,
  loading: () => (
    <div className="flex items-center justify-center" style={{ height: 500 }}>
      <p className="text-gray-500 text-sm">Loading globe...</p>
    </div>
  ),
});

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState("");
  const [globeSignals, setGlobeSignals] = useState<Signal[]>([]);
  const [globeWidth, setGlobeWidth] = useState(900);
  const [integrationCount, setIntegrationCount] = useState<{ configured: number; total: number }>({ configured: 0, total: 0 });
  const { connected, lastMessage } = useWebSocket("dashboard");

  useEffect(() => {
    getDashboard()
      .then(setStats)
      .catch((e) => setError(e.message));
    getSignals({ has_location: "true" })
      .then((sigs) => setGlobeSignals(sigs.filter((s) => s.lat && s.lon)))
      .catch(() => {});
    getIntegrationStatus()
      .then((data) => {
        const entries = Object.values(data);
        setIntegrationCount({ configured: entries.filter((i) => i.configured).length, total: entries.length });
      })
      .catch(() => {});
    // Responsive globe width
    const updateWidth = () => setGlobeWidth(Math.min(window.innerWidth - 300, 1100));
    updateWidth();
    window.addEventListener("resize", updateWidth);
    const interval = setInterval(() => {
      getDashboard().then(setStats).catch(() => {});
      getSignals({ has_location: "true" })
        .then((sigs) => setGlobeSignals(sigs.filter((s) => s.lat && s.lon)))
        .catch(() => {});
    }, 30000);
    return () => { clearInterval(interval); window.removeEventListener("resize", updateWidth); };
  }, []);

  useEffect(() => {
    if (lastMessage?.type === "stats.update") {
      getDashboard().then(setStats).catch(() => {});
    }
  }, [lastMessage]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Intelligence Dashboard</h1>
          <p className="text-sm text-gray-400 mt-1">Public feeds in one place. Items marked [SAMPLE] are made up.</p>
        </div>
        <div className="flex items-center gap-3">
          <span className={cn(
            "flex items-center gap-2 text-xs px-3 py-1 rounded-full",
            connected ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"
          )}>
            <span className={cn("w-2 h-2 rounded-full", connected ? "bg-green-500" : "bg-red-500")} />
            {connected ? "Live" : "Disconnected"}
          </span>
        </div>
      </div>

      {error && (
        <div className="bg-red-500/10 border border-red-500/20 text-red-400 px-4 py-3 rounded-lg text-sm">
          Backend not reachable: {error}. Start the backend with{" "}
          <code className="bg-gray-800 px-1 rounded">python -m backend.main</code>
        </div>
      )}

      {/* Threat Level */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">
              Average severity of open alerts
            </h2>
            <p className="text-5xl font-bold mt-2" style={{
              color: (stats?.threat_level ?? 0) > 60 ? "#ef4444" :
                     (stats?.threat_level ?? 0) > 30 ? "#f97316" : "#22c55e"
            }}>
              {stats?.threat_level?.toFixed(0) ?? "—"}
            </p>
          </div>
          <div className="w-48 h-4 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-1000"
              style={{
                width: `${stats?.threat_level ?? 0}%`,
                background: "linear-gradient(90deg, #22c55e, #eab308, #ef4444)",
              }}
            />
          </div>
        </div>
      </div>

      {/* 3D Intelligence Globe — Full Width Thermal View */}
      <div className="bg-black border border-gray-800 rounded-xl overflow-hidden relative">
        <div className="absolute top-4 left-6 z-10">
          <h2 className="text-xs font-medium text-gray-500 uppercase tracking-[0.2em]">Signal map</h2>
          <p className="text-[10px] text-gray-600 mt-0.5 font-mono">{globeSignals.length} active signals &middot; thermal overlay</p>
        </div>
        <div className="absolute top-4 right-6 z-10 flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-blue-900" />
            <span className="text-[9px] text-gray-600 uppercase">Low</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-purple-700" />
            <span className="text-[9px] text-gray-600 uppercase">Med</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-red-600" />
            <span className="text-[9px] text-gray-600 uppercase">High</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-yellow-400" />
            <span className="text-[9px] text-gray-600 uppercase">Critical</span>
          </div>
        </div>
        <div className="flex justify-center" style={{ marginTop: -20, marginBottom: -20 }}>
          <GlobeView
            points={globeSignals.map(s => ({ lat: s.lat!, lng: s.lon!, label: s.summary, severity: s.severity, module: s.module }))}
            heatmapData={globeSignals.map(s => ({ lat: s.lat!, lng: s.lon!, weight: s.severity }))}
            width={globeWidth}
            height={600}
            onPointClick={(p) => console.log("Signal clicked:", p)}
          />
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-5 gap-4">
        <StatCard label="Entities" value={stats?.total_entities ?? 0} color="#3b82f6" />
        <StatCard label="Signals (24h)" value={stats?.total_signals ?? 0} color="#8b5cf6" />
        <StatCard label="Active Alerts" value={stats?.total_alerts ?? 0} color="#ef4444" />
        <StatCard label="Data Feeds" value={Object.values(stats?.feed_status ?? {}).filter((s) => s === "connected").length} color="#22c55e" suffix={`/${Object.keys(stats?.feed_status ?? {}).length} live`} />
        <StatCard label="Integrations" value={integrationCount.configured} color="#f59e0b" suffix={`/${integrationCount.total}`} />
      </div>

      {/* Alerts by Tier */}
      <div className="grid grid-cols-4 gap-4">
        {(["critical", "high", "medium", "low"] as const).map((tier) => (
          <div key={tier} className="bg-gray-900 border border-gray-800 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-400 capitalize">{tier}</span>
              <span className="w-3 h-3 rounded-full" style={{ backgroundColor: TIER_COLORS[tier] }} />
            </div>
            <p className="text-2xl font-bold mt-1" style={{ color: TIER_COLORS[tier] }}>
              {stats?.alerts_by_tier?.[tier] ?? 0}
            </p>
          </div>
        ))}
      </div>

      {/* Module Signal Activity */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
          Signals by Module (24h)
        </h2>
        <div className="grid grid-cols-3 gap-3">
          {Object.entries(MODULE_LABELS).map(([key, label]) => (
            <div key={key} className="flex items-center justify-between bg-gray-800/50 rounded-lg px-3 py-2">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: MODULE_COLORS[key] }} />
                <span className="text-sm text-gray-300">{label}</span>
              </div>
              <span className="text-sm font-mono text-gray-400">
                {stats?.signals_by_module?.[key] ?? 0}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Alerts */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
          Recent Alerts
        </h2>
        {stats?.recent_alerts?.length ? (
          <div className="space-y-2">
            {stats.recent_alerts.map((alert) => (
              <div key={alert.id} className="flex items-center gap-4 bg-gray-800/50 rounded-lg px-4 py-3">
                <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: TIER_COLORS[alert.risk_tier] }} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200 truncate">{alert.description}</p>
                  <p className="text-xs text-gray-500">
                    {MODULE_LABELS[alert.module] ?? alert.module} &middot; {alert.alert_type}
                  </p>
                </div>
                <div className="text-right flex-shrink-0">
                  <p className="text-sm font-mono" style={{ color: TIER_COLORS[alert.risk_tier] }}>
                    {alert.risk_score.toFixed(0)}
                  </p>
                  <p className="text-xs text-gray-500">{formatTimeAgo(alert.created_at)}</p>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-sm text-gray-500">No open alerts.</p>
        )}
      </div>
    </div>
  );
}

function StatCard({ label, value, color, suffix = "" }: { label: string; value: number; color: string; suffix?: string }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
      <p className="text-sm text-gray-400">{label}</p>
      <p className="text-3xl font-bold mt-1" style={{ color }}>
        {value.toLocaleString()}{suffix}
      </p>
    </div>
  );
}
