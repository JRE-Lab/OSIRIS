"use client";

import { useEffect, useState } from "react";
import {
  getIntegrationStatus,
  getSigmaRules,
  getYaraRules,
  sigmaScan,
  yaraScan,
  sigmaReload,
  yaraReload,
  getMaltegoConfig,
  getMetabaseGuide,
  type IntegrationInfo,
  type SigmaRulesResponse,
  type YaraRulesResponse,
  type SigmaScanResult,
  type YaraScanResult,
  type MaltegoConfig,
  type MetabaseGuide,
} from "@/lib/api";

const INTEGRATION_META: Record<string, { label: string; description: string; color: string; category: string }> = {
  misp: { label: "MISP", description: "Threat intelligence sharing platform", color: "#3b82f6", category: "Threat Intel" },
  opencti: { label: "OpenCTI", description: "Cyber threat intelligence (GraphQL)", color: "#8b5cf6", category: "Threat Intel" },
  shodan: { label: "Shodan", description: "Internet device search engine", color: "#ef4444", category: "Recon" },
  thehive: { label: "TheHive", description: "Incident response & case management", color: "#f97316", category: "IR" },
  spiderfoot: { label: "SpiderFoot", description: "Automated OSINT scanning", color: "#22c55e", category: "OSINT" },
  maltego: { label: "Maltego CE", description: "Entity graph transforms (local)", color: "#06b6d4", category: "Analysis" },
  sigma: { label: "Sigma Rules", description: "YAML detection rule engine", color: "#a855f7", category: "Detection" },
  yara: { label: "YARA", description: "Pattern matching for threat detection", color: "#ec4899", category: "Detection" },
  geoserver: { label: "GeoServer", description: "WMS/WFS geospatial tile server", color: "#14b8a6", category: "Geospatial" },
  metabase: { label: "Metabase", description: "SQL analytics dashboard", color: "#6366f1", category: "Analytics" },
};

export default function IntegrationsPage() {
  const [status, setStatus] = useState<Record<string, IntegrationInfo>>({});
  const [sigmaRules, setSigmaRules] = useState<SigmaRulesResponse | null>(null);
  const [yaraRules, setYaraRules] = useState<YaraRulesResponse | null>(null);
  const [maltegoConfig, setMaltegoConfig] = useState<MaltegoConfig | null>(null);
  const [metabaseGuide, setMetabaseGuide] = useState<MetabaseGuide | null>(null);
  const [sigmaScanResult, setSigmaScanResult] = useState<SigmaScanResult | null>(null);
  const [yaraScanResult, setYaraScanResult] = useState<YaraScanResult | null>(null);
  const [loading, setLoading] = useState("");
  const [expandedPanel, setExpandedPanel] = useState<string | null>(null);

  useEffect(() => {
    getIntegrationStatus().then(setStatus).catch(() => {});
    getSigmaRules().then(setSigmaRules).catch(() => {});
    getYaraRules().then(setYaraRules).catch(() => {});
    getMaltegoConfig().then(setMaltegoConfig).catch(() => {});
    getMetabaseGuide().then(setMetabaseGuide).catch(() => {});
  }, []);

  const configuredCount = Object.values(status).filter((s) => s.configured).length;
  const totalCount = Object.keys(status).length;

  async function handleSigmaScan() {
    setLoading("sigma-scan");
    try {
      const result = await sigmaScan();
      setSigmaScanResult(result);
    } catch {}
    setLoading("");
  }

  async function handleYaraScan() {
    setLoading("yara-scan");
    try {
      const result = await yaraScan();
      setYaraScanResult(result);
    } catch {}
    setLoading("");
  }

  async function handleSigmaReload() {
    setLoading("sigma-reload");
    try {
      const res = await sigmaReload();
      const rules = await getSigmaRules();
      setSigmaRules(rules);
      alert(`Loaded ${res.loaded} Sigma rules (${res.total} total)`);
    } catch {}
    setLoading("");
  }

  async function handleYaraReload() {
    setLoading("yara-reload");
    try {
      const res = await yaraReload();
      const rules = await getYaraRules();
      setYaraRules(rules);
      alert(`Loaded ${res.loaded} YARA rules (${res.total} total)`);
    } catch {}
    setLoading("");
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Integrations</h1>
          <p className="text-sm text-gray-400 mt-1">
            External tool connections, detection engines, and analytics
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs bg-gray-800 px-3 py-1.5 rounded-full text-gray-300">
            <span className="text-green-400 font-bold">{configuredCount}</span>
            <span className="text-gray-500"> / {totalCount} active</span>
          </span>
        </div>
      </div>

      {/* Integration Status Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        {Object.entries(INTEGRATION_META).map(([key, meta]) => {
          const info = status[key];
          const configured = info?.configured ?? false;
          const isExpanded = expandedPanel === key;
          return (
            <button
              key={key}
              onClick={() => setExpandedPanel(isExpanded ? null : key)}
              className={`bg-gray-900 border rounded-xl p-4 text-left transition-all hover:border-gray-600 ${
                isExpanded ? "border-amber-500/50 ring-1 ring-amber-500/20" : "border-gray-800"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span
                  className="text-[10px] uppercase tracking-wider font-medium px-1.5 py-0.5 rounded"
                  style={{ color: meta.color, backgroundColor: `${meta.color}15` }}
                >
                  {meta.category}
                </span>
                <span
                  className={`w-2.5 h-2.5 rounded-full ${
                    configured ? "bg-green-500" : "bg-gray-600"
                  }`}
                />
              </div>
              <h3 className="text-sm font-semibold text-gray-200">{meta.label}</h3>
              <p className="text-[11px] text-gray-500 mt-0.5 leading-tight">{meta.description}</p>
              {info?.rule_count !== undefined && (
                <p className="text-[10px] text-gray-600 mt-1 font-mono">
                  {info.rule_count} rules loaded
                </p>
              )}
              {info?.url && (
                <p className="text-[10px] text-gray-600 mt-1 font-mono truncate">{String(info.url)}</p>
              )}
            </button>
          );
        })}
      </div>

      {/* Sigma Rules Panel */}
      {(expandedPanel === "sigma" || expandedPanel === null) && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">
                Sigma Detection Engine
              </h2>
              <p className="text-xs text-gray-500 mt-1">
                {sigmaRules?.total ?? 0} rules loaded &middot; Drop <code className="bg-gray-800 px-1 rounded">.yml</code> files in <code className="bg-gray-800 px-1 rounded">data/sigma_rules/</code>
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleSigmaReload}
                disabled={loading === "sigma-reload"}
                className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors disabled:opacity-50"
              >
                {loading === "sigma-reload" ? "Loading..." : "Reload Rules"}
              </button>
              <button
                onClick={handleSigmaScan}
                disabled={loading === "sigma-scan" || (sigmaRules?.total ?? 0) === 0}
                className="text-xs bg-purple-600 hover:bg-purple-500 text-white px-3 py-1.5 rounded transition-colors disabled:opacity-50"
              >
                {loading === "sigma-scan" ? "Scanning..." : "Scan Signals"}
              </button>
            </div>
          </div>

          {sigmaRules && sigmaRules.rules.length > 0 ? (
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {sigmaRules.rules.map((rule, i) => (
                <div key={rule.id || i} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                  <div className="min-w-0 flex-1">
                    <p className="text-xs text-gray-300 truncate">{rule.title}</p>
                    <p className="text-[10px] text-gray-500 truncate">{rule.description}</p>
                  </div>
                  <span className={`text-[10px] px-2 py-0.5 rounded font-mono ml-2 flex-shrink-0 ${
                    rule.level === "critical" ? "bg-red-500/20 text-red-400" :
                    rule.level === "high" ? "bg-orange-500/20 text-orange-400" :
                    rule.level === "medium" ? "bg-yellow-500/20 text-yellow-400" :
                    "bg-gray-700 text-gray-400"
                  }`}>
                    {rule.level}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-600">No rules loaded. Add .yml files to data/sigma_rules/ and click Reload.</p>
          )}

          {sigmaScanResult && (
            <div className="mt-4 bg-gray-800/50 rounded-lg p-4">
              <p className="text-xs text-gray-400">
                Scanned <span className="text-gray-200 font-mono">{sigmaScanResult.scanned}</span> signals &mdash;{" "}
                <span className={sigmaScanResult.matches > 0 ? "text-red-400 font-bold" : "text-green-400"}>
                  {sigmaScanResult.matches} matches
                </span>
              </p>
              {sigmaScanResult.results.slice(0, 5).map((r, i) => (
                <div key={i} className="mt-2 text-[11px] bg-gray-900 rounded p-2">
                  <p className="text-gray-300 truncate">{String((r.signal as Record<string, unknown>).summary ?? "")}</p>
                  <p className="text-red-400 mt-0.5">
                    Matched: {r.matched_rules.map((mr) => String((mr as Record<string, unknown>).title ?? "")).join(", ")}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* YARA Panel */}
      {(expandedPanel === "yara" || expandedPanel === null) && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">
                YARA Pattern Matching
              </h2>
              <p className="text-xs text-gray-500 mt-1">
                {yaraRules?.total ?? 0} rules loaded &middot;{" "}
                {yaraRules?.native ? (
                  <span className="text-green-400">Native yara-python</span>
                ) : (
                  <span className="text-yellow-400">Regex fallback</span>
                )} &middot; Drop <code className="bg-gray-800 px-1 rounded">.yar</code> files in <code className="bg-gray-800 px-1 rounded">data/yara_rules/</code>
              </p>
            </div>
            <div className="flex gap-2">
              <button
                onClick={handleYaraReload}
                disabled={loading === "yara-reload"}
                className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors disabled:opacity-50"
              >
                {loading === "yara-reload" ? "Loading..." : "Reload Rules"}
              </button>
              <button
                onClick={handleYaraScan}
                disabled={loading === "yara-scan" || (yaraRules?.total ?? 0) === 0}
                className="text-xs bg-pink-600 hover:bg-pink-500 text-white px-3 py-1.5 rounded transition-colors disabled:opacity-50"
              >
                {loading === "yara-scan" ? "Scanning..." : "Scan Signals"}
              </button>
            </div>
          </div>

          {yaraRules && yaraRules.rules.length > 0 ? (
            <div className="space-y-1 max-h-48 overflow-y-auto">
              {yaraRules.rules.map((rule, i) => (
                <div key={i} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-2">
                  <span className="text-xs text-gray-300 font-mono">{rule.name}</span>
                  <span className="text-[10px] text-gray-500">
                    {rule.source_hash ? `#${rule.source_hash}` : `${rule.pattern_count ?? 0} patterns`}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-gray-600">No rules loaded. Add .yar files to data/yara_rules/ and click Reload.</p>
          )}

          {yaraScanResult && (
            <div className="mt-4 bg-gray-800/50 rounded-lg p-4">
              <p className="text-xs text-gray-400">
                Scanned <span className="text-gray-200 font-mono">{yaraScanResult.scanned}</span> signals &mdash;{" "}
                <span className={yaraScanResult.matches > 0 ? "text-red-400 font-bold" : "text-green-400"}>
                  {yaraScanResult.matches} matches
                </span>
              </p>
            </div>
          )}
        </div>
      )}

      {/* Maltego Transforms Panel */}
      {expandedPanel === "maltego" && maltegoConfig && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
            Maltego CE Local Transforms
          </h2>
          <p className="text-xs text-gray-500 mb-4">
            Configure these endpoints in Maltego CE as Local Transforms. Base URL:{" "}
            <code className="bg-gray-800 px-1.5 py-0.5 rounded text-cyan-400">{maltegoConfig.settings.api_base}</code>
          </p>
          <div className="space-y-2">
            {maltegoConfig.transforms.map((t) => (
              <div key={t.name} className="bg-gray-800/50 rounded-lg px-4 py-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-gray-200 font-medium">{t.display}</span>
                  <span className="text-[10px] bg-cyan-500/10 text-cyan-400 px-2 py-0.5 rounded font-mono">{t.name}</span>
                </div>
                <p className="text-xs text-gray-500 mt-1">{t.description}</p>
                <p className="text-[10px] text-gray-600 font-mono mt-1">{t.url}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Metabase Guide Panel */}
      {expandedPanel === "metabase" && metabaseGuide && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
            Metabase Setup Guide
          </h2>
          <div className="space-y-2 mb-6">
            {metabaseGuide.steps.map((step, i) => (
              <div key={i} className="flex gap-3 text-xs">
                <span className="text-gray-600 font-mono flex-shrink-0 w-4">{i + 1}.</span>
                <span className="text-gray-400">{step.replace(/^\d+\.\s*/, "")}</span>
              </div>
            ))}
          </div>
          <h3 className="text-xs text-gray-500 uppercase mb-2">Suggested Dashboards</h3>
          <div className="grid grid-cols-2 gap-2">
            {metabaseGuide.suggested_dashboards.map((d, i) => (
              <div key={i} className="bg-gray-800/50 rounded px-3 py-2">
                <p className="text-xs text-gray-300 font-medium">{d.name}</p>
                {d.charts && (
                  <p className="text-[10px] text-gray-500 mt-0.5">{d.charts.join(" | ")}</p>
                )}
                {d.description && (
                  <p className="text-[10px] text-gray-500 mt-0.5">{d.description}</p>
                )}
              </div>
            ))}
          </div>
          <h3 className="text-xs text-gray-500 uppercase mt-4 mb-2">Key Database Tables</h3>
          <div className="space-y-1">
            {metabaseGuide.key_tables.map((t, i) => (
              <p key={i} className="text-[11px] text-gray-400 font-mono">{t}</p>
            ))}
          </div>
        </div>
      )}

      {/* GeoServer Panel */}
      {expandedPanel === "geoserver" && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">
            GeoServer Configuration
          </h2>
          <p className="text-xs text-gray-500">
            {status.geoserver?.configured ? (
              <>Connected to <code className="bg-gray-800 px-1 rounded text-green-400">{String(status.geoserver.url)}</code></>
            ) : (
              <>Not configured. Set <code className="bg-gray-800 px-1 rounded">GEOSERVER_URL</code> in .env to connect.</>
            )}
          </p>
          <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
            <div className="bg-gray-800/50 rounded px-3 py-2">
              <span className="text-gray-500">WMS Tiles</span>
              <p className="text-gray-400 mt-0.5">Leaflet overlay layers for geospatial module</p>
            </div>
            <div className="bg-gray-800/50 rounded px-3 py-2">
              <span className="text-gray-500">WFS Features</span>
              <p className="text-gray-400 mt-0.5">Vector feature queries (GeoJSON output)</p>
            </div>
          </div>
        </div>
      )}

      {/* Connection Info for External Tools */}
      {(expandedPanel === "misp" || expandedPanel === "opencti" || expandedPanel === "shodan" || expandedPanel === "thehive" || expandedPanel === "spiderfoot") && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">
            {INTEGRATION_META[expandedPanel]?.label} Connection
          </h2>
          {status[expandedPanel]?.configured ? (
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-500" />
              <span className="text-sm text-green-400">Connected</span>
              {status[expandedPanel]?.url && (
                <span className="text-xs text-gray-500 font-mono ml-2">{String(status[expandedPanel].url)}</span>
              )}
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="w-2 h-2 rounded-full bg-gray-600" />
                <span className="text-sm text-gray-400">Not configured</span>
              </div>
              <p className="text-xs text-gray-500">
                Set the following in your <code className="bg-gray-800 px-1 rounded">.env</code> file:
              </p>
              <div className="mt-2 space-y-1">
                {expandedPanel === "shodan" ? (
                  <code className="block text-xs text-amber-400 bg-gray-800/50 rounded px-3 py-1.5 font-mono">SHODAN_API_KEY=your_key</code>
                ) : (
                  <>
                    <code className="block text-xs text-amber-400 bg-gray-800/50 rounded px-3 py-1.5 font-mono">
                      {expandedPanel.toUpperCase()}_URL=https://your-instance
                    </code>
                    <code className="block text-xs text-amber-400 bg-gray-800/50 rounded px-3 py-1.5 font-mono">
                      {expandedPanel.toUpperCase()}_API_KEY=your_key
                    </code>
                  </>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
