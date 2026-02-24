"use client";

import { useEffect, useState } from "react";
import { getEntities, type Entity } from "@/lib/api";
import { formatTimeAgo } from "@/lib/utils";

const TYPE_COLORS: Record<string, string> = {
  person: "#3b82f6",
  org: "#f97316",
  wallet: "#8b5cf6",
  country: "#22c55e",
  vessel: "#06b6d4",
};

export default function ActorsPage() {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [search, setSearch] = useState("");

  useEffect(() => {
    getEntities({ module: "actors", limit: "100" }).then(setEntities).catch(() => {});
  }, []);

  const filtered = search
    ? entities.filter((e) => e.name.toLowerCase().includes(search.toLowerCase()))
    : entities;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Actor Network Mapping</h1>
        <p className="text-sm text-gray-400 mt-1">Entity resolution, relationship mapping, network analysis</p>
      </div>

      {/* Search */}
      <input
        type="text"
        placeholder="Search actors..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        className="w-full bg-gray-900 border border-gray-800 rounded-lg px-4 py-2 text-sm text-gray-200 placeholder-gray-600 focus:outline-none focus:border-amber-500"
      />

      {/* Entity List */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Tracked Actors ({filtered.length})</h2>
        {filtered.length === 0 ? (
          <p className="text-sm text-gray-500">No actors tracked. Add entities via the API or enable feeds with AI entity extraction.</p>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {filtered.map((e) => (
              <div key={e.id} className="bg-gray-800/50 rounded-lg px-4 py-3">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: TYPE_COLORS[e.entity_type] || "#64748b" }} />
                  <span className="text-sm font-medium text-gray-200">{e.name}</span>
                  <span className="text-xs bg-gray-700 text-gray-400 px-1.5 py-0.5 rounded">{e.entity_type}</span>
                </div>
                {e.aliases.length > 0 && (
                  <p className="text-xs text-gray-500 mt-1">Aliases: {e.aliases.join(", ")}</p>
                )}
                <p className="text-xs text-gray-600 mt-0.5">Last seen: {formatTimeAgo(e.last_seen)}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
