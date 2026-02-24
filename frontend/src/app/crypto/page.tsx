"use client";

import { useEffect, useState, useCallback } from "react";
import { getAlerts, getSignals, type Alert, type Signal } from "@/lib/api";
import { TIER_COLORS, formatTimeAgo } from "@/lib/utils";

interface CryptoPrice {
  symbol: string;
  name: string;
  price: number;
  change24h: number;
  volume: number;
  marketCap: number;
}

const COIN_COLORS: Record<string, string> = {
  BTC: "#f7931a",
  ETH: "#627eea",
  XMR: "#ff6600",
  ZEC: "#ecb244",
};

function parsePriceSignal(s: Signal): CryptoPrice | null {
  if (s.category !== "market_data") return null;
  const raw = s.raw_data ?? {};
  const symbol = String(raw.symbol ?? "").toUpperCase();
  if (!symbol) return null;
  return {
    symbol,
    name: String(raw.name ?? raw.coin ?? symbol),
    price: Number(raw.price_usd ?? raw.price ?? 0),
    change24h: Number(raw.change_24h ?? raw.price_change_percentage_24h ?? 0),
    volume: Number(raw.volume_24h ?? raw.total_volume ?? 0),
    marketCap: Number(raw.market_cap ?? 0),
  };
}

export default function CryptoPage() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchData = useCallback(() => {
    getAlerts({ module: "crypto" }).then(setAlerts).catch(() => {});
    getSignals({ module: "crypto", limit: "100" })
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

  // Extract latest prices (one per coin, most recent)
  const priceMap = new Map<string, CryptoPrice>();
  signals.forEach((s) => {
    const p = parsePriceSignal(s);
    if (p && !priceMap.has(p.symbol)) {
      priceMap.set(p.symbol, p);
    }
  });
  const prices = Array.from(priceMap.values());

  // Volatility alerts
  const volatileSignals = signals.filter((s) => s.severity >= 3);
  const nonPriceSignals = signals.filter((s) => s.category !== "market_data");

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Crypto Monitor</h1>
          <p className="text-sm text-gray-400 mt-1">
            Live cryptocurrency prices, address tracking, blockchain risk scoring
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."}
          </span>
          <button onClick={fetchData} className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors">
            Refresh
          </button>
        </div>
      </div>

      {/* Live Price Tickers */}
      <div className={`grid gap-4 ${prices.length > 0 ? `grid-cols-${Math.min(prices.length, 4)}` : "grid-cols-4"}`}>
        {prices.length > 0 ? prices.map((p) => {
          const color = COIN_COLORS[p.symbol] ?? "#8b5cf6";
          const isUp = p.change24h >= 0;
          return (
            <div key={p.symbol} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
                  <span className="text-sm font-bold text-gray-300">{p.symbol}</span>
                  <span className="text-xs text-gray-500">{p.name}</span>
                </div>
                <span className={`text-xs font-mono px-1.5 py-0.5 rounded ${
                  isUp ? "bg-green-500/10 text-green-400" : "bg-red-500/10 text-red-400"
                }`}>
                  {isUp ? "+" : ""}{p.change24h.toFixed(2)}%
                </span>
              </div>
              <p className="text-3xl font-bold" style={{ color }}>
                ${p.price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </p>
              <div className="flex items-center gap-4 mt-2 text-[10px] text-gray-500">
                <span>Vol: ${(p.volume / 1e9).toFixed(2)}B</span>
                {p.marketCap > 0 && <span>MCap: ${(p.marketCap / 1e9).toFixed(1)}B</span>}
              </div>
            </div>
          );
        }) : (
          <>
            {["BTC", "ETH", "XMR", "ZEC"].map((sym) => (
              <div key={sym} className="bg-gray-900 border border-gray-800 rounded-xl p-5">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: COIN_COLORS[sym] }} />
                  <span className="text-sm font-bold text-gray-300">{sym}</span>
                </div>
                <p className="text-3xl font-bold text-gray-600">—</p>
                <p className="text-[10px] text-gray-600 mt-1">Waiting for CoinGecko feed...</p>
              </div>
            ))}
          </>
        )}
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Signals</p>
          <p className="text-3xl font-bold mt-1 text-purple-400">{signals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Volatility Alerts</p>
          <p className="text-3xl font-bold mt-1 text-amber-400">{volatileSignals.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Active Alerts</p>
          <p className="text-3xl font-bold mt-1 text-red-400">{alerts.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Tracked Events</p>
          <p className="text-3xl font-bold mt-1 text-cyan-400">{nonPriceSignals.length}</p>
        </div>
      </div>

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
          <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Risk Alerts</h2>
          <div className="space-y-2">
            {alerts.map((a) => (
              <div key={a.id} className="flex items-center gap-4 bg-gray-800/50 rounded-lg px-4 py-3">
                <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ backgroundColor: TIER_COLORS[a.risk_tier] }} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200">{a.description}</p>
                  <p className="text-xs text-gray-500">{a.alert_type} &middot; Score: {a.risk_score.toFixed(1)}</p>
                </div>
                <span className="text-xs px-2 py-0.5 rounded capitalize" style={{
                  backgroundColor: TIER_COLORS[a.risk_tier] + "20",
                  color: TIER_COLORS[a.risk_tier],
                }}>{a.risk_tier}</span>
                <span className="text-xs text-gray-500">{formatTimeAgo(a.created_at)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Signal History */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">Signal History ({signals.length})</h2>
        {signals.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <p>No crypto signals yet</p>
            <p className="text-sm mt-1">CoinGecko feed is live (no API key needed) — data appears within 2 minutes</p>
          </div>
        ) : (
          <div className="space-y-2 max-h-[400px] overflow-y-auto">
            {signals.map((s) => {
              const isPrice = s.category === "market_data";
              const sym = String(s.raw_data?.symbol ?? "").toUpperCase();
              return (
                <div key={s.id} className="bg-gray-800/50 rounded-lg px-4 py-2.5 hover:bg-gray-800/70 transition-colors">
                  <div className="flex items-start gap-3">
                    <span className={`flex-shrink-0 mt-0.5 px-1.5 py-0.5 rounded text-[9px] font-bold ${
                      isPrice ? "bg-purple-500/20 text-purple-400" : "bg-cyan-500/20 text-cyan-400"
                    }`}>
                      {isPrice ? sym || "PRICE" : s.category ?? "crypto"}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-gray-300">{s.summary}</p>
                      <span className="text-[10px] text-gray-500">{formatTimeAgo(s.timestamp)}</span>
                    </div>
                    {s.severity >= 3 && (
                      <span className="text-[9px] px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400">
                        {s.severity >= 4 ? "HIGH VOL" : "VOLATILE"}
                      </span>
                    )}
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
