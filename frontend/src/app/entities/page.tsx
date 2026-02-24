"use client";

import { useEffect, useState } from "react";
import { getEntities, type Entity } from "@/lib/api";
import { MODULE_LABELS, formatTimeAgo } from "@/lib/utils";

const TYPE_COLORS: Record<string, string> = {
  person: "#3b82f6", org: "#f97316", wallet: "#8b5cf6",
  country: "#22c55e", vessel: "#06b6d4", frequency: "#eab308", ip: "#ef4444",
};

export default function EntitiesPage() {
  const [entities, setEntities] = useState<Entity[]>([]);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");

  useEffect(() => {
    const params: Record<string, string> = { limit: "200" };
    if (search) params.search = search;
    if (typeFilter) params.entity_type = typeFilter;
    getEntities(params).then(setEntities).catch(() => {});
  }, [search, typeFilter]);

  const types = ["", "person", "org", "wallet", "country", "vessel", "frequency", "ip"];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Entity Explorer</h1>
        <p className="text-sm text-gray-400 mt-1">Cross-module entity search and relationship discovery</p>
      </div>

      <div className="flex gap-3">
        <input
          type="text"
          placeholder="Search entities..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="flex-1 bg-gray-900 border border-gray-800 rounded-lg px-4 py-2 text-sm text-gray-200 placeholder-gray-600 focus:outline-none focus:border-amber-500"
        />
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="bg-gray-900 border border-gray-800 rounded-lg px-3 py-2 text-sm text-gray-300"
        >
          {types.map((t) => (
            <option key={t} value={t}>{t || "All types"}</option>
          ))}
        </select>
      </div>

      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        {entities.length === 0 ? (
          <p className="text-sm text-gray-500">No entities found. Enable feeds with AI entity extraction, or add entities via the API.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 text-xs uppercase">
                <th className="text-left pb-3">Name</th>
                <th className="text-left pb-3">Type</th>
                <th className="text-left pb-3">Source Module</th>
                <th className="text-left pb-3">Aliases</th>
                <th className="text-right pb-3">Last Seen</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {entities.map((e) => (
                <tr key={e.id} className="hover:bg-gray-800/50 cursor-pointer">
                  <td className="py-2 text-gray-200 font-medium">{e.name}</td>
                  <td className="py-2">
                    <span className="text-xs px-2 py-0.5 rounded" style={{
                      backgroundColor: (TYPE_COLORS[e.entity_type] || "#64748b") + "20",
                      color: TYPE_COLORS[e.entity_type] || "#64748b",
                    }}>{e.entity_type}</span>
                  </td>
                  <td className="py-2 text-gray-400">{MODULE_LABELS[e.module_source] || e.module_source}</td>
                  <td className="py-2 text-gray-500 text-xs">{e.aliases.join(", ") || "—"}</td>
                  <td className="py-2 text-right text-gray-500">{formatTimeAgo(e.last_seen)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
