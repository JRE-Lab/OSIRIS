"use client";

import { useEffect, useState } from "react";
import { getSignals, type Signal } from "@/lib/api";
import { SEVERITY_COLORS, formatTimeAgo } from "@/lib/utils";

const INDICATORS = [
  { name: "Civil Unrest", categories: ["protest", "violence", "governance"], weights: { protest: 2.0, violence: 3.0, governance: 1.5 } },
  { name: "Humanitarian Stress", categories: ["drought", "health", "displacement"], weights: { drought: 2.5, health: 2.0, displacement: 2.0 } },
  { name: "Economic Shock", categories: ["inflation", "currency", "employment"], weights: { inflation: 2.5, currency: 2.0, employment: 1.5 } },
];

export default function CrisisPage() {
  const [signals, setSignals] = useState<Signal[]>([]);

  useEffect(() => {
    getSignals({ module: "crisis", limit: "100" }).then(setSignals).catch(() => {});
    const interval = setInterval(() => {
      getSignals({ module: "crisis", limit: "100" }).then(setSignals).catch(() => {});
    }, 15000);
    return () => clearInterval(interval);
  }, []);

  function computeScore(indicator: typeof INDICATORS[number]) {
    let score = 0;
    const rationale: string[] = [];
    for (const sig of signals) {
      const w = indicator.weights[sig.category as keyof typeof indicator.weights];
      if (w) {
        score += sig.severity * w;
        rationale.push(`${sig.category}:${sig.severity}x${w}`);
      }
    }
    return { score: Math.round(score * 10) / 10, rationale };
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Crisis Early Warning</h1>
        <p className="text-sm text-gray-400 mt-1">Real-time crisis indicator fusion from GDELT, RSS, and OSINT feeds</p>
      </div>

      {/* Indicator Gauges */}
      <div className="grid grid-cols-3 gap-4">
        {INDICATORS.map((ind) => {
          const { score } = computeScore(ind);
          const color = score > 20 ? "#ef4444" : score > 10 ? "#f97316" : score > 5 ? "#eab308" : "#22c55e";
          return (
            <div key={ind.name} className="bg-gray-900 border border-gray-800 rounded-xl p-6">
              <h3 className="text-sm text-gray-400 uppercase tracking-wider">{ind.name}</h3>
              <p className="text-4xl font-bold mt-2" style={{ color }}>{score}</p>
              <div className="mt-3 flex gap-1">
                {ind.categories.map((cat) => (
                  <span key={cat} className="text-xs bg-gray-800 text-gray-400 px-2 py-0.5 rounded">{cat}</span>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Signal Timeline */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Signal Timeline</h2>
        {signals.length === 0 ? (
          <p className="text-sm text-gray-500">No crisis signals yet. Feeds are collecting data...</p>
        ) : (
          <div className="space-y-2 max-h-96 overflow-y-auto">
            {signals.map((sig) => (
              <div key={sig.id} className="flex items-start gap-3 bg-gray-800/50 rounded-lg px-4 py-3">
                <span className="w-2 h-2 mt-1.5 rounded-full flex-shrink-0" style={{ backgroundColor: SEVERITY_COLORS[sig.severity] }} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200">{sig.summary}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {sig.category} &middot; Severity {sig.severity} &middot; {sig.location || "Global"} &middot; {sig.feed_source}
                  </p>
                </div>
                <span className="text-xs text-gray-500 flex-shrink-0">{formatTimeAgo(sig.timestamp)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
