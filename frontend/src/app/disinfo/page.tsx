"use client";

import { useEffect, useState } from "react";
import { getSignals, type Signal } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

export default function DisinfoPage() {
  const [signals, setSignals] = useState<Signal[]>([]);

  useEffect(() => {
    getSignals({ module: "disinfo", limit: "100" }).then(setSignals).catch(() => {});
  }, []);

  const platforms = signals.reduce((acc, s) => {
    const p = s.raw_data?.platform as string || "unknown";
    acc[p] = (acc[p] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Disinformation Tracking</h1>
        <p className="text-sm text-gray-400 mt-1">Narrative propagation monitoring, platform spread analysis, fact-check integration</p>
      </div>

      {/* Platform Distribution */}
      <div className="grid grid-cols-5 gap-3">
        {Object.entries(platforms).map(([platform, count]) => (
          <div key={platform} className="bg-gray-900 border border-gray-800 rounded-lg p-4 text-center">
            <p className="text-xs text-gray-500 capitalize">{platform}</p>
            <p className="text-2xl font-bold mt-1 text-pink-400">{count}</p>
          </div>
        ))}
        {Object.keys(platforms).length === 0 && (
          <div className="col-span-5 bg-gray-900 border border-gray-800 rounded-lg p-4 text-center text-gray-500 text-sm">
            No disinformation signals yet. Enable social media feeds to begin tracking.
          </div>
        )}
      </div>

      {/* Narrative Feed */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Narrative Signal Feed</h2>
        <div className="space-y-2 max-h-[500px] overflow-y-auto">
          {signals.map((sig) => (
            <div key={sig.id} className="bg-gray-800/50 rounded-lg px-4 py-3">
              <div className="flex items-start justify-between">
                <p className="text-sm text-gray-200 flex-1">{sig.summary}</p>
                <span className="text-xs text-gray-500 ml-4 flex-shrink-0">{formatTimeAgo(sig.timestamp)}</span>
              </div>
              <div className="flex gap-2 mt-2">
                {sig.category && <span className="text-xs bg-pink-500/10 text-pink-400 px-2 py-0.5 rounded">{sig.category}</span>}
                {sig.location && <span className="text-xs bg-gray-700 text-gray-400 px-2 py-0.5 rounded">{sig.location}</span>}
                <span className="text-xs bg-gray-700 text-gray-400 px-2 py-0.5 rounded">Sev: {sig.severity}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
