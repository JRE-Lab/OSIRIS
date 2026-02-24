"use client";

import { useEffect, useState } from "react";
import { getHealth, type HealthStatus } from "@/lib/api";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => {});
  }, []);

  const sections = [
    { title: "Claude AI", keys: ["ANTHROPIC_API_KEY", "AI_DAILY_BUDGET_USD", "AI_MODEL"] },
    { title: "News & OSINT", keys: ["NEWSAPI_KEY", "GDELT_ENABLED", "RSS_FEEDS"] },
    { title: "Social Media", keys: ["TWITTER_BEARER_TOKEN", "REDDIT_CLIENT_ID", "TELEGRAM_API_ID"] },
    { title: "Blockchain", keys: ["ETHERSCAN_API_KEY", "BLOCKCHAIN_COM_API_KEY"] },
    { title: "Weather", keys: ["OPENWEATHERMAP_API_KEY", "NOAA_ENABLED"] },
    { title: "Aviation", keys: ["OPENSKY_USERNAME", "FAA_NOTAM_ENABLED"] },
    { title: "Economics", keys: ["FRED_API_KEY"] },
    { title: "Geospatial", keys: ["COPERNICUS_USERNAME", "SENTINEL_HUB_CLIENT_ID"] },
    { title: "Maritime / AIS", keys: ["AISSTREAM_API_KEY"] },
    { title: "RTL-SDR", keys: ["RTL_SDR_ENABLED", "RTL_SDR_DEVICE_INDEX", "RTL_SDR_SAMPLE_RATE"] },
    { title: "MISP (Threat Intel)", keys: ["MISP_URL", "MISP_API_KEY"] },
    { title: "OpenCTI (Cyber Intel)", keys: ["OPENCTI_URL", "OPENCTI_API_KEY"] },
    { title: "Shodan (Device Search)", keys: ["SHODAN_API_KEY"] },
    { title: "TheHive (Incident Response)", keys: ["THEHIVE_URL", "THEHIVE_API_KEY"] },
    { title: "SpiderFoot (OSINT)", keys: ["SPIDERFOOT_URL", "SPIDERFOOT_API_KEY"] },
    { title: "GeoServer (Tile Server)", keys: ["GEOSERVER_URL", "GEOSERVER_USERNAME", "GEOSERVER_PASSWORD"] },
    { title: "Metabase (Analytics)", keys: ["METABASE_URL", "METABASE_USERNAME", "METABASE_PASSWORD"] },
  ];

  const feeds = health?.feeds ?? {};
  const feedEntries = Object.entries(feeds);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Settings</h1>
        <p className="text-sm text-gray-400 mt-1">API keys, feed configuration, and system settings</p>
      </div>

      {/* System Status */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">System Status</h2>
        <div className="grid grid-cols-3 gap-4 text-sm">
          <div>
            <span className="text-gray-500">Backend</span>
            <p className={health ? "text-green-400" : "text-red-400"}>{health ? "Connected" : "Disconnected"}</p>
          </div>
          <div>
            <span className="text-gray-500">Version</span>
            <p className="text-gray-300">{health?.version || "\u2014"}</p>
          </div>
          <div>
            <span className="text-gray-500">WebSocket Clients</span>
            <p className="text-gray-300">{health?.websocket_connections ?? "\u2014"}</p>
          </div>
        </div>
      </div>

      {/* Feed Status */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Feed Status</h2>
        {feedEntries.length > 0 ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {feedEntries.map(([name, status]) => {
              const isOk = status === "ok" || status === "running" || status === "connected";
              return (
                <div
                  key={name}
                  className="flex items-center gap-2 bg-gray-800/50 rounded px-3 py-2"
                >
                  <span
                    className={`w-2 h-2 rounded-full flex-shrink-0 ${
                      isOk ? "bg-green-500" : "bg-red-500"
                    }`}
                  />
                  <div className="min-w-0">
                    <p className="text-xs text-gray-300 font-mono truncate">{name}</p>
                    <p className={`text-[10px] ${isOk ? "text-green-400" : "text-red-400"}`}>
                      {status}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-xs text-gray-500">
            {health ? "No feed status reported by backend." : "Connect to backend to view feed status."}
          </p>
        )}
      </div>

      {/* API Key Configuration */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Configuration</h2>
        <p className="text-xs text-gray-500 mb-4">
          API keys are configured via the <code className="bg-gray-800 px-1 rounded">.env</code> file in the OSIRIS root directory.
          Copy <code className="bg-gray-800 px-1 rounded">.env.example</code> to <code className="bg-gray-800 px-1 rounded">.env</code> and fill in your keys.
        </p>
        <div className="space-y-4">
          {sections.map((section) => (
            <div key={section.title}>
              <h3 className="text-xs text-gray-500 uppercase mb-2">{section.title}</h3>
              <div className="space-y-1">
                {section.keys.map((key) => (
                  <div key={key} className="flex items-center justify-between bg-gray-800/50 rounded px-3 py-1.5">
                    <span className="text-xs text-gray-400 font-mono">{key}</span>
                    <span className="text-xs text-gray-600">Set in .env</span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Live SDR Configuration */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-3">Live SDR Configuration</h2>
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex-shrink-0">
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24"
              fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
              className="text-cyan-400">
              <path d="M12 14a2 2 0 100-4 2 2 0 000 4zM16.24 7.76a6 6 0 010 8.49M7.76 16.24a6 6 0 010-8.49M19.07 4.93a10 10 0 010 14.14M4.93 19.07a10 10 0 010-14.14" />
            </svg>
          </div>
          <div>
            <p className="text-sm text-gray-300">
              To enable live spectrum visualization, connect an RTL-SDR USB dongle and set{" "}
              <code className="bg-gray-800 px-1.5 py-0.5 rounded text-cyan-400 text-xs">RTL_SDR_ENABLED=true</code>{" "}
              in <code className="bg-gray-800 px-1.5 py-0.5 rounded text-xs">.env</code>.
              OSIRIS will capture IQ samples and classify signals using the MASINT module.
            </p>
            <div className="mt-3 grid grid-cols-3 gap-3 text-xs">
              <div className="bg-gray-800/50 rounded px-3 py-2">
                <span className="text-gray-500">Device</span>
                <p className="text-gray-300 font-mono mt-0.5">RTL_SDR_DEVICE_INDEX</p>
              </div>
              <div className="bg-gray-800/50 rounded px-3 py-2">
                <span className="text-gray-500">Sample Rate</span>
                <p className="text-gray-300 font-mono mt-0.5">RTL_SDR_SAMPLE_RATE</p>
              </div>
              <div className="bg-gray-800/50 rounded px-3 py-2">
                <span className="text-gray-500">Status</span>
                <p className="text-gray-300 font-mono mt-0.5">
                  {feeds["rtl_sdr"] ? (
                    <span className={feeds["rtl_sdr"] === "ok" || feeds["rtl_sdr"] === "running" ? "text-green-400" : "text-red-400"}>
                      {feeds["rtl_sdr"]}
                    </span>
                  ) : (
                    "Not connected"
                  )}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
