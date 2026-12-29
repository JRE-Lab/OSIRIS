"use client";

import { useEffect, useState, useCallback } from "react";
import dynamic from "next/dynamic";
import { getSignals, type Signal } from "@/lib/api";
import type { FlightMarker } from "@/components/FlightMap";

const FlightMap = dynamic(() => import("@/components/FlightMap"), {
  ssr: false,
  loading: () => (
    <div className="bg-gray-900 border border-gray-800 rounded-xl min-h-[600px] flex items-center justify-center">
      <p className="text-gray-500 text-sm">Loading flight map...</p>
    </div>
  ),
});

function parseFlight(signal: Signal): FlightMarker {
  const raw = signal.raw_data ?? {};
  return {
    callsign: String(raw.callsign ?? raw.call_sign ?? "").trim() || "Unknown",
    icao24: String(raw.icao24 ?? raw.icao ?? "------"),
    origin_country: String(raw.origin_country ?? raw.country ?? "Unknown"),
    lat: signal.lat ?? Number(raw.latitude ?? 0),
    lon: signal.lon ?? Number(raw.longitude ?? 0),
    altitude_ft: Number(raw.altitude_ft ?? raw.baro_altitude ?? raw.geo_altitude ?? 0),
    velocity_kts: Number(raw.velocity_kts ?? raw.velocity ?? 0),
    heading_deg: Number(raw.heading_deg ?? raw.true_track ?? raw.heading ?? 0),
    on_ground: Boolean(raw.on_ground ?? false),
    airline: String(raw.airline ?? ""),
    origin_airport: String(raw.origin_airport ?? ""),
    dest_airport: String(raw.dest_airport ?? ""),
    feed_source: signal.feed_source ?? "",
  };
}

/** Altitude-based color for table rows */
function altColor(alt_ft: number, on_ground: boolean): string {
  if (on_ground) return "text-yellow-500";
  if (alt_ft < 10000) return "text-green-400";
  if (alt_ft < 25000) return "text-cyan-400";
  if (alt_ft < 35000) return "text-blue-400";
  return "text-purple-400";
}

export default function FlightsPage() {
  const [flights, setFlights] = useState<FlightMarker[]>([]);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [selectedCallsign, setSelectedCallsign] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "us" | "intl" | "ground">("all");
  const [searchTerm, setSearchTerm] = useState("");

  const fetchFlights = useCallback(() => {
    getSignals({ module: "flights" })
      .then((sigs) => {
        const located = sigs.filter((s) => s.lat != null && s.lon != null);
        setFlights(located.map(parseFlight));
        setLastUpdated(new Date());
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchFlights();
    const interval = setInterval(fetchFlights, 30000);
    return () => clearInterval(interval);
  }, [fetchFlights]);

  // Derived counts
  const usFlights = flights.filter((f) => f.origin_country === "United States");
  const intlFlights = flights.filter((f) => f.origin_country !== "United States");
  const groundCount = flights.filter((f) => f.on_ground).length;
  const airborne = flights.length - groundCount;
  const avgAlt = airborne > 0
    ? Math.round(flights.filter((f) => !f.on_ground).reduce((s, f) => s + f.altitude_ft, 0) / airborne)
    : 0;

  // Filter and search
  const filteredFlights = flights.filter((f) => {
    if (filter === "us" && f.origin_country !== "United States") return false;
    if (filter === "intl" && f.origin_country === "United States") return false;
    if (filter === "ground" && !f.on_ground) return false;
    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      return (
        f.callsign.toLowerCase().includes(term) ||
        f.icao24.toLowerCase().includes(term) ||
        f.origin_country.toLowerCase().includes(term) ||
        (f.airline && f.airline.toLowerCase().includes(term)) ||
        (f.origin_airport && f.origin_airport.toLowerCase().includes(term)) ||
        (f.dest_airport && f.dest_airport.toLowerCase().includes(term))
      );
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Flight Tracking</h1>
          <p className="text-sm text-gray-400 mt-1">
            Aircraft positions from the OpenSky Network. Made-up flights replace them if it cannot be reached, marked [SAMPLE].
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-gray-500">
            {lastUpdated ? `Updated ${lastUpdated.toLocaleTimeString()}` : "Loading..."}
          </span>
          <button
            onClick={fetchFlights}
            className="text-xs bg-gray-800 hover:bg-gray-700 text-gray-300 px-3 py-1.5 rounded transition-colors"
          >
            Refresh
          </button>
        </div>
      </div>

      {/* Stats Bar */}
      <div className="grid grid-cols-5 gap-4">
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Total Aircraft</p>
          <p className="text-3xl font-bold mt-1 text-sky-400">{flights.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">US Domestic</p>
          <p className="text-3xl font-bold mt-1 text-blue-400">{usFlights.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">International</p>
          <p className="text-3xl font-bold mt-1 text-cyan-400">{intlFlights.length}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Airborne</p>
          <p className="text-3xl font-bold mt-1 text-green-400">{airborne}</p>
        </div>
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <p className="text-sm text-gray-400">Avg Altitude</p>
          <p className="text-3xl font-bold mt-1 text-purple-400">
            {avgAlt > 0 ? `FL${Math.round(avgAlt / 100)}` : "—"}
          </p>
        </div>
      </div>

      {/* Map */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-4">
            <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider">Live Aircraft Map</h2>
            {/* Altitude Legend */}
            <div className="flex items-center gap-3 text-[10px]">
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-yellow-500" />Ground</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-green-500" />&lt;FL100</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-cyan-500" />FL100-250</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-blue-500" />FL250-350</span>
              <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-purple-500" />&gt;FL350</span>
            </div>
          </div>
          <span className="text-[10px] text-gray-600 font-mono">
            {filteredFlights.length} aircraft · auto-refresh 30s
          </span>
        </div>
        <FlightMap
          flights={filteredFlights}
          height="600px"
          selectedCallsign={selectedCallsign}
          onFlightClick={(f) => setSelectedCallsign(f.callsign === selectedCallsign ? null : f.callsign)}
        />
      </div>

      {/* Filter Bar + Search */}
      <div className="flex items-center gap-4">
        <div className="flex gap-1">
          {(
            [
              ["all", "All"],
              ["us", "US Domestic"],
              ["intl", "International"],
              ["ground", "On Ground"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setFilter(key)}
              className={`text-xs px-3 py-1.5 rounded transition-colors ${
                filter === key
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
          placeholder="Search callsign, ICAO, country, airport..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-1.5 text-xs text-gray-300 placeholder-gray-500 focus:outline-none focus:border-sky-500/50"
        />
      </div>

      {/* Flight Table */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-6">
        <h2 className="text-sm font-medium text-gray-400 uppercase tracking-wider mb-4">
          Flight Register ({filteredFlights.length})
        </h2>
        {filteredFlights.length > 0 ? (
          <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-gray-900">
                <tr className="text-left text-gray-500 border-b border-gray-800">
                  <th className="pb-3 pr-4 font-medium">Callsign</th>
                  <th className="pb-3 pr-4 font-medium">ICAO24</th>
                  <th className="pb-3 pr-4 font-medium">Origin</th>
                  <th className="pb-3 pr-4 font-medium">Route</th>
                  <th className="pb-3 pr-4 font-medium">Altitude</th>
                  <th className="pb-3 pr-4 font-medium">Speed</th>
                  <th className="pb-3 pr-4 font-medium">Heading</th>
                  <th className="pb-3 font-medium">Source</th>
                </tr>
              </thead>
              <tbody>
                {filteredFlights.map((f, i) => (
                  <tr
                    key={`${f.icao24}-${i}`}
                    onClick={() => setSelectedCallsign(f.callsign === selectedCallsign ? null : f.callsign)}
                    className={`border-b border-gray-800/50 cursor-pointer transition-colors ${
                      selectedCallsign === f.callsign
                        ? "bg-sky-500/10"
                        : "hover:bg-gray-800/30"
                    }`}
                  >
                    <td className="py-2.5 pr-4 text-gray-200 font-medium">{f.callsign}</td>
                    <td className="py-2.5 pr-4 text-gray-500 font-mono text-xs">{f.icao24}</td>
                    <td className="py-2.5 pr-4 text-gray-400 text-xs">{f.origin_country}</td>
                    <td className="py-2.5 pr-4 text-gray-400 text-xs">
                      {f.origin_airport && f.dest_airport
                        ? `${f.origin_airport} → ${f.dest_airport}`
                        : "—"}
                    </td>
                    <td className={`py-2.5 pr-4 font-mono text-xs ${altColor(f.altitude_ft, f.on_ground)}`}>
                      {f.on_ground ? "GND" : `FL${Math.round(f.altitude_ft / 100).toString().padStart(3, "0")}`}
                    </td>
                    <td className="py-2.5 pr-4 text-gray-300 font-mono text-xs">
                      {f.velocity_kts.toFixed(0)} kts
                    </td>
                    <td className="py-2.5 pr-4 text-gray-300 font-mono text-xs">
                      {f.heading_deg.toFixed(0)}&deg;
                    </td>
                    <td className="py-2.5 text-xs">
                      <span className={`px-1.5 py-0.5 rounded text-[10px] ${
                        f.feed_source === "opensky"
                          ? "bg-purple-500/20 text-purple-400"
                          : "bg-blue-500/20 text-blue-400"
                      }`}>
                        {f.feed_source === "opensky" ? "World" : "US"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-sm text-gray-500">
            {flights.length > 0
              ? "No flights match the current filter."
              : "No flight data available. Waiting for ADS-B signals..."}
          </p>
        )}
      </div>
    </div>
  );
}
