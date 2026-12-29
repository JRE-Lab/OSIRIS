"use client";

import { useEffect, useState } from "react";
import { getFeedStatus, toggleFeed, type FeedStatus } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

const STATUS_COLORS: Record<string, string> = {
  connected: "#22c55e",
  sample: "#a78bfa",
  idle: "#eab308",
  error: "#ef4444",
  disabled: "#64748b",
};

export default function FeedsPage() {
  const [feeds, setFeeds] = useState<Record<string, FeedStatus>>({});

  useEffect(() => {
    getFeedStatus().then(setFeeds).catch(() => {});
    const interval = setInterval(() => {
      getFeedStatus().then(setFeeds).catch(() => {});
    }, 10000);
    return () => clearInterval(interval);
  }, []);

  async function handleToggle(name: string, currentEnabled: boolean) {
    await toggleFeed(name, !currentEnabled);
    getFeedStatus().then(setFeeds).catch(() => {});
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Data Feeds</h1>
        <p className="text-sm text-gray-400 mt-1">Real-time data source management and monitoring</p>
      </div>

      <div className="grid grid-cols-1 gap-3">
        {Object.entries(feeds).length === 0 ? (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-6 text-center text-gray-500">
            <p>No feeds registered. Start the backend to initialize feed connections.</p>
          </div>
        ) : (
          Object.entries(feeds).map(([name, feed]) => (
            <div key={name} className="bg-gray-900 border border-gray-800 rounded-xl p-4 flex items-center gap-4">
              <span className="w-3 h-3 rounded-full" style={{ backgroundColor: STATUS_COLORS[feed.status] || "#64748b" }} />
              <div className="flex-1">
                <p className="text-sm font-medium text-gray-200 uppercase">{name}</p>
                <p className="text-xs text-gray-500">
                  Status: {feed.status === "sample" ? "sample data" : feed.status} &middot; Signals: {feed.signal_count}
                  {feed.last_fetch && ` · Last fetch: ${formatTimeAgo(feed.last_fetch)}`}
                  {feed.error_message && <span className="text-red-400"> · {feed.error_message}</span>}
                </p>
              </div>
              <button
                onClick={() => handleToggle(name, feed.enabled)}
                className={`px-3 py-1 rounded text-xs font-medium transition-colors ${
                  feed.enabled
                    ? "bg-green-500/10 text-green-400 hover:bg-green-500/20"
                    : "bg-gray-700 text-gray-400 hover:bg-gray-600"
                }`}
              >
                {feed.enabled ? "Enabled" : "Disabled"}
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
