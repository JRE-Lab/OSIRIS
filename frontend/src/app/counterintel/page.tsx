"use client";

import { useEffect, useState } from "react";
import { getCounterIntelPersonnel, getCounterIntelLogs, getAlerts, type CounterIntelPerson, type CounterIntelLog, type Alert } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

const CLEARANCE_COLORS: Record<string, string> = {
  "Unclassified": "#6b7280",
  "Confidential": "#3b82f6",
  "Secret": "#f97316",
  "Top Secret": "#ef4444",
};

const ALERT_TYPE_LABELS: Record<string, string> = {
  repeated_failed_logins: "Failed Logins",
  off_hours_access: "Off-Hours",
  high_volume_file_access: "High Volume",
  clearance_violation: "Clearance Violation",
  unapproved_access: "Unapproved Access",
  large_data_transfer: "Large Transfer",
  usb_exfiltration: "USB Exfil",
};

const ALERT_COLORS: Record<string, string> = {
  repeated_failed_logins: "#eab308",
  off_hours_access: "#eab308",
  high_volume_file_access: "#f97316",
  clearance_violation: "#ef4444",
  unapproved_access: "#f97316",
  large_data_transfer: "#f97316",
  usb_exfiltration: "#ef4444",
};

export default function CounterIntelPage() {
  const [personnel, setPersonnel] = useState<CounterIntelPerson[]>([]);
  const [logs, setLogs] = useState<CounterIntelLog[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [selectedUser, setSelectedUser] = useState<string>("");
  const [showFlaggedOnly, setShowFlaggedOnly] = useState(false);

  useEffect(() => {
    getCounterIntelPersonnel().then(setPersonnel).catch(() => {});
    getCounterIntelLogs({ limit: "200" }).then(setLogs).catch(() => {});
    getAlerts({ module: "counterintel", limit: "50" }).then(setAlerts).catch(() => {});
    const interval = setInterval(() => {
      getCounterIntelPersonnel().then(setPersonnel).catch(() => {});
      getCounterIntelLogs({ limit: "200" }).then(setLogs).catch(() => {});
    }, 15000);
    return () => clearInterval(interval);
  }, []);

  const filteredLogs = logs.filter((log) => {
    if (selectedUser && log.user_id !== selectedUser) return false;
    if (showFlaggedOnly && !log.flagged) return false;
    return true;
  });

  // Aggregate stats
  const highRiskCount = personnel.filter((p) => p.risk_score >= 70).length;
  const flaggedCount = logs.filter((l) => l.flagged).length;
  const criticalAlerts = alerts.filter((a) => a.risk_tier === "critical" || a.risk_tier === "high").length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Counterintelligence / Insider Threat</h1>
        <p className="text-sm text-gray-400 mt-1">
          7-rule insider threat detection: failed logins, off-hours access, clearance violations, data exfiltration
        </p>
        <p className="text-xs text-violet-300 mt-2">Sample data. The people and events are fictional. Alerts and scores come from running the rules on them.</p>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Monitored Personnel</p>
          <p className="text-3xl font-bold mt-1">{personnel.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">High-Risk Users</p>
          <p className="text-3xl font-bold mt-1" style={{ color: highRiskCount > 0 ? "#ef4444" : "#22c55e" }}>
            {highRiskCount}
          </p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Flagged Events</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{flaggedCount}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <p className="text-xs text-gray-500 uppercase tracking-wider">Critical/High Alerts</p>
          <p className="text-3xl font-bold mt-1" style={{ color: criticalAlerts > 0 ? "#ef4444" : "#22c55e" }}>
            {criticalAlerts}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-5 gap-4">
        {/* Personnel Risk Table */}
        <div className="col-span-2 bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Personnel Risk Scores</h2>
          {personnel.length === 0 ? (
            <p className="text-sm text-gray-500">No personnel records loaded. Import via API.</p>
          ) : (
            <div className="space-y-1 max-h-96 overflow-y-auto">
              {personnel.map((p) => (
                <div
                  key={p.id}
                  className={`flex items-center gap-3 px-3 py-2 rounded-lg cursor-pointer hover:bg-gray-800/50 ${selectedUser === p.user_id ? "bg-gray-800/50 border border-gray-700" : ""}`}
                  onClick={() => setSelectedUser(selectedUser === p.user_id ? "" : p.user_id)}
                >
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-200 font-medium">{p.name}</p>
                    <p className="text-xs text-gray-500">{p.user_id} &middot; {p.department}</p>
                  </div>
                  <span
                    className="text-xs px-2 py-0.5 rounded"
                    style={{
                      backgroundColor: CLEARANCE_COLORS[p.clearance] + "20",
                      color: CLEARANCE_COLORS[p.clearance],
                    }}
                  >
                    {p.clearance}
                  </span>
                  <div className="w-14 text-right">
                    <span
                      className="text-sm font-bold"
                      style={{ color: p.risk_score >= 70 ? "#ef4444" : p.risk_score >= 40 ? "#f97316" : "#22c55e" }}
                    >
                      {p.risk_score.toFixed(0)}
                    </span>
                  </div>
                  {p.alert_count > 0 && (
                    <span className="text-xs bg-red-900/30 text-red-400 px-1.5 py-0.5 rounded">
                      {p.alert_count}
                    </span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Access Log */}
        <div className="col-span-3 bg-gray-900 border border-gray-800 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">
              Access Log {selectedUser ? `(${selectedUser})` : "(All)"}
            </h2>
            <label className="flex items-center gap-2 text-xs text-gray-500 cursor-pointer">
              <input
                type="checkbox"
                checked={showFlaggedOnly}
                onChange={(e) => setShowFlaggedOnly(e.target.checked)}
                className="rounded bg-gray-800 border-gray-700"
              />
              Flagged only
            </label>
          </div>
          {filteredLogs.length === 0 ? (
            <p className="text-sm text-gray-500">No access logs to display.</p>
          ) : (
            <div className="space-y-1 max-h-96 overflow-y-auto">
              {filteredLogs.slice(0, 100).map((log) => (
                <div
                  key={log.id}
                  className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm ${log.flagged ? "bg-red-900/10 border border-red-900/30" : "bg-gray-800/30"}`}
                >
                  <span className={`w-2 h-2 rounded-full flex-shrink-0 ${log.flagged ? "bg-red-500" : log.status === "failed" ? "bg-yellow-500" : "bg-green-500"}`} />
                  <span className="text-gray-400 w-16 flex-shrink-0">{log.user_id}</span>
                  <span className="text-xs bg-gray-800 text-gray-400 px-2 py-0.5 rounded w-24 text-center flex-shrink-0">
                    {log.event_type}
                  </span>
                  <span className={`text-xs w-14 flex-shrink-0 ${log.status === "failed" ? "text-red-400" : "text-gray-500"}`}>
                    {log.status}
                  </span>
                  <span className="text-gray-500 text-xs flex-1 truncate">
                    {log.asset_path || log.asset_id || "—"}
                  </span>
                  {log.bytes_out > 0 && (
                    <span className="text-xs text-amber-400 flex-shrink-0">
                      {(log.bytes_out / 1024 / 1024).toFixed(1)}MB
                    </span>
                  )}
                  <span className="text-xs text-gray-500 flex-shrink-0">{formatTimeAgo(log.timestamp)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Alerts */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Insider Threat Alerts</h2>
        {alerts.length === 0 ? (
          <p className="text-sm text-gray-500">No insider threat alerts. Detection rules are monitoring access logs.</p>
        ) : (
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {alerts.map((alert) => (
              <div key={alert.id} className="flex items-start gap-3 bg-gray-800/50 rounded-lg px-4 py-3">
                <span
                  className="mt-0.5 text-xs font-medium px-2 py-0.5 rounded flex-shrink-0"
                  style={{
                    backgroundColor: (ALERT_COLORS[alert.alert_type] || "#6b7280") + "20",
                    color: ALERT_COLORS[alert.alert_type] || "#6b7280",
                  }}
                >
                  {ALERT_TYPE_LABELS[alert.alert_type] || alert.alert_type}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200">{alert.description}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    Risk: {alert.risk_score.toFixed(0)} &middot; {alert.risk_tier}
                  </p>
                </div>
                <span className="text-xs text-gray-500 flex-shrink-0">{formatTimeAgo(alert.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
