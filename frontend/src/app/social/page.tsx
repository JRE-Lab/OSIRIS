"use client";

import { useEffect, useState, useCallback } from "react";
import { getSignals, type Signal } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

const SOURCE_CONFIG: Record<string, { color: string; bg: string; label: string; icon: string }> = {
  reddit: { color: "#ff4500", bg: "bg-orange-500/10", label: "Reddit", icon: "r/" },
  twitter: { color: "#1da1f2", bg: "bg-sky-500/10", label: "Twitter/X", icon: "@" },
};

function getEngagement(raw: Record<string, unknown>): { upvotes: number; comments: number; retweets: number; likes: number } {
  return {
    upvotes: Number(raw.upvotes ?? raw.score ?? 0),
    comments: Number(raw.num_comments ?? raw.comments ?? 0),
    retweets: Number(raw.retweet_count ?? raw.retweets ?? 0),
    likes: Number(raw.like_count ?? raw.likes ?? raw.upvotes ?? 0),
  };
}

export default function SocialPage() {
  const [signals, setSignals] = useState<Signal[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [sourceFilter, setSourceFilter] = useState<"all" | "reddit" | "twitter">("all");
  const [searchTerm, setSearchTerm] = useState("");

  const fetchData = useCallback(() => {
    getSignals({ module: "social", limit: "200" })
      .then((sigs) => {
        setSignals(sigs);
        setLastUpdated(new Date());
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 60000);
    return () => clearInterval(interval);
  }, [fetchData]);

  // Derived stats
  const redditSignals = signals.filter((s) => s.category === "reddit");
  const twitterSignals = signals.filter((s) => s.category === "twitter");
  const highEngagement = signals.filter((s) => s.severity >= 3);
  const totalEngagement = signals.reduce((sum, s) => {
    const e = getEngagement(s.raw_data);
    return sum + e.upvotes + e.likes + e.retweets;
  }, 0);

  // Subreddit breakdown
  const subredditCounts: Record<string, number> = {};
  redditSignals.forEach((s) => {
    const sub = String(s.raw_data?.subreddit ?? "unknown");
    subredditCounts[sub] = (subredditCounts[sub] || 0) + 1;
  });
  const topSubreddits = Object.entries(subredditCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 8);

  // Filter and search
  const filtered = signals.filter((s) => {
    if (sourceFilter === "reddit" && s.category !== "reddit") return false;
    if (sourceFilter === "twitter" && s.category !== "twitter") return false;
    if (searchTerm) {
      return s.summary.toLowerCase().includes(searchTerm.toLowerCase());
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Social Intelligence</h1>
          <p className="text-sm text-gray-400 mt-1">
            Live social media monitoring — Reddit &amp; Twitter/X OSINT feeds
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."}
          </span>
          <button
            onClick={fetchData}
            className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-5 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Posts</p>
          <p className="text-3xl font-bold mt-1 text-sky-400">{signals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Reddit</p>
          <p className="text-3xl font-bold mt-1" style={{ color: "#ff4500" }}>{redditSignals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Twitter/X</p>
          <p className="text-3xl font-bold mt-1" style={{ color: "#1da1f2" }}>{twitterSignals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">High Engagement</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{highEngagement.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Engagement</p>
          <p className="text-3xl font-bold mt-1 text-green-400">{totalEngagement.toLocaleString()}</p>
        </div>
      </div>

      {/* Subreddit Breakdown */}
      {topSubreddits.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Top Subreddits</h2>
          <div className="grid grid-cols-4 gap-3">
            {topSubreddits.map(([sub, count]) => (
              <div key={sub} className="bg-gray-800/50 rounded-lg px-4 py-3 flex items-center justify-between">
                <span className="text-sm text-orange-400 font-medium">r/{sub}</span>
                <span className="text-sm font-mono text-gray-400">{count}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filter Bar */}
      <div className="flex items-center gap-4">
        <div className="flex gap-1">
          {([["all", "All Sources"], ["reddit", "Reddit"], ["twitter", "Twitter/X"]] as const).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setSourceFilter(key)}
              className={`text-xs px-3 py-1.5 rounded transition-colors ${
                sourceFilter === key
                  ? "bg-sky-500/20 text-sky-400 border border-sky-500/30"
                  : "bg-gray-800 text-gray-400 hover:bg-gray-700 border border-transparent"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        <input
          type="text"
          placeholder="Search posts..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-1.5 text-xs text-gray-300 placeholder-gray-500 focus:outline-none focus:border-sky-500/50"
        />
        <span className="text-xs text-gray-600">{filtered.length} results</span>
      </div>

      {/* Social Feed */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
          Live Social Feed ({filtered.length})
        </h2>
        {filtered.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p className="text-lg">No social signals yet</p>
            <p className="text-sm mt-1">
              Reddit feed is live (no key needed). Twitter requires TWITTER_BEARER_TOKEN in .env
            </p>
          </div>
        ) : (
          <div className="space-y-3 max-h-[600px] overflow-y-auto">
            {filtered.map((s) => {
              const src = SOURCE_CONFIG[s.category] ?? SOURCE_CONFIG.reddit;
              const eng = getEngagement(s.raw_data);
              const subreddit = String(s.raw_data?.subreddit ?? "");
              const author = String(s.raw_data?.author ?? s.raw_data?.author_id ?? "");
              const url = String(s.raw_data?.url ?? "");

              return (
                <div key={s.id} className="bg-gray-800/50 rounded-lg px-4 py-3 hover:bg-gray-800/70 transition-colors">
                  <div className="flex items-start gap-3">
                    {/* Source badge */}
                    <div className={`flex-shrink-0 mt-0.5 px-2 py-0.5 rounded text-[10px] font-bold ${src.bg}`} style={{ color: src.color }}>
                      {src.icon}{s.category === "reddit" ? subreddit : ""}
                    </div>
                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-gray-200 leading-relaxed">{s.summary}</p>
                      <div className="flex items-center gap-4 mt-2 text-[10px] text-gray-500">
                        {author && <span>by {author}</span>}
                        <span>{formatTimeAgo(s.timestamp)}</span>
                        {/* Engagement metrics */}
                        {s.category === "reddit" && (
                          <>
                            <span className="text-orange-400">{eng.upvotes.toLocaleString()} upvotes</span>
                            <span>{eng.comments} comments</span>
                          </>
                        )}
                        {s.category === "twitter" && (
                          <>
                            <span className="text-sky-400">{eng.retweets.toLocaleString()} RT</span>
                            <span>{eng.likes.toLocaleString()} likes</span>
                          </>
                        )}
                        {url && (
                          <a
                            href={url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-sky-500 hover:text-sky-400"
                          >
                            Source
                          </a>
                        )}
                      </div>
                    </div>
                    {/* Severity indicator */}
                    <div className="flex-shrink-0">
                      <span className={`inline-block w-2 h-2 rounded-full ${
                        s.severity >= 4 ? "bg-red-500" :
                        s.severity >= 3 ? "bg-amber-500" :
                        s.severity >= 2 ? "bg-yellow-500" : "bg-gray-600"
                      }`} />
                    </div>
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
