"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: "grid" },
  { href: "/crisis", label: "Crisis Warning", icon: "alert-triangle" },
  { href: "/actors", label: "Actor Networks", icon: "users" },
  { href: "/social", label: "Social Influence", icon: "share-2" },
  { href: "/finint", label: "Financial Intel", icon: "dollar-sign" },
  { href: "/orbat", label: "Order of Battle", icon: "shield" },
  { href: "/masint", label: "MASINT Sensors", icon: "radio" },
  { href: "/supply-chain", label: "Supply Chain", icon: "truck" },
  { href: "/sigint", label: "SIGINT Radio", icon: "wifi" },
  { href: "/crypto", label: "Crypto Monitor", icon: "bitcoin" },
  { href: "/disinfo", label: "Disinformation", icon: "message-circle" },
  { href: "/geospatial", label: "Geospatial", icon: "map" },
  { href: "/maritime", label: "Maritime", icon: "anchor" },
  { href: "/flights", label: "Flights", icon: "plane" },
  { href: "/wmd", label: "WMD/CBRNE", icon: "zap" },
  { href: "/counterintel", label: "Counterintel", icon: "eye" },
  { type: "divider" as const },
  { href: "/entities", label: "Entities", icon: "database" },
  { href: "/reports", label: "Reports", icon: "file-text" },
  { href: "/feeds", label: "Data Feeds", icon: "rss" },
  { href: "/integrations", label: "Integrations", icon: "puzzle" },
  { href: "/settings", label: "Settings", icon: "settings" },
] as const;

// Simple SVG icon mapping
function NavIcon({ name }: { name: string }) {
  const icons: Record<string, string> = {
    grid: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    "alert-triangle": "M12 2L2 22h20L12 2zM12 9v5M12 17h0",
    users: "M17 21v-2a4 4 0 00-4-4H5a4 4 0 00-4 4v2M9 11a4 4 0 100-8 4 4 0 000 8zM23 21v-2a4 4 0 00-3-3.87M16 3.13a4 4 0 010 7.75",
    "share-2": "M18 8a3 3 0 100-6 3 3 0 000 6zM6 15a3 3 0 100-6 3 3 0 000 6zM18 22a3 3 0 100-6 3 3 0 000 6zM8.59 13.51l6.83 3.98M15.41 6.51l-6.82 3.98",
    "dollar-sign": "M12 1v22M17 5H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6",
    shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    radio: "M12 14a2 2 0 100-4 2 2 0 000 4zM16.24 7.76a6 6 0 010 8.49M7.76 16.24a6 6 0 010-8.49M19.07 4.93a10 10 0 010 14.14M4.93 19.07a10 10 0 010-14.14",
    truck: "M1 3h15v13H1zM16 8h4l3 3v5h-7V8zM5.5 21a2.5 2.5 0 100-5 2.5 2.5 0 000 5zM18.5 21a2.5 2.5 0 100-5 2.5 2.5 0 000 5z",
    wifi: "M5 12.55a11 11 0 0114.08 0M1.42 9a16 16 0 0121.16 0M8.53 16.11a6 6 0 016.95 0M12 20h0",
    bitcoin: "M9.5 2v2M14.5 2v2M9.5 20v2M14.5 20v2M7 4h8a4 4 0 010 8H7zM7 12h9a4 4 0 010 8H7z",
    "message-circle": "M21 11.5a8.38 8.38 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.38 8.38 0 01-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.38 8.38 0 013.8-.9h.5a8.48 8.48 0 018 8v.5z",
    map: "M1 6l7-3 8 3 7-3v18l-7 3-8-3-7 3V6zM8 3v18M16 6v18",
    anchor: "M12 2a3 3 0 00-3 3c0 1.3.8 2.4 2 2.8V11H8l4 8 4-8h-3V7.8c1.2-.4 2-1.5 2-2.8a3 3 0 00-3-3z",
    plane: "M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z",
    database: "M12 2C6.48 2 2 4.02 2 6.5V17.5C2 19.98 6.48 22 12 22S22 19.98 22 17.5V6.5C22 4.02 17.52 2 12 2zM2 12c0 2.48 4.48 4.5 10 4.5s10-2.02 10-4.5",
    "file-text": "M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8zM14 2v6h6M16 13H8M16 17H8M10 9H8",
    rss: "M4 11a9 9 0 019 9M4 4a16 16 0 0116 16M5 19a1 1 0 100-2 1 1 0 000 2z",
    puzzle: "M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71M14 11a5 5 0 00-7.54-.54l-3 3a5 5 0 007.07 7.07l1.71-1.71",
    zap: "M13 2L3 14h9l-1 10 10-12h-9l1-10z",
    eye: "M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8zM12 9a3 3 0 100 6 3 3 0 000-6z",
    settings: "M12 15a3 3 0 100-6 3 3 0 000 6z",
  };

  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24"
      fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d={icons[name] || icons.grid} />
    </svg>
  );
}

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-56 bg-gray-900 border-r border-gray-800 flex flex-col h-screen">
      {/* Logo */}
      <div className="p-4 border-b border-gray-800">
        <h1 className="text-xl font-bold tracking-wider">
          <span className="text-amber-400">OSIRIS</span>
          <span className="text-xs ml-2 text-gray-500">v1.4.0</span>
        </h1>
        <p className="text-[10px] text-gray-500 mt-0.5 uppercase tracking-widest">
          Signal Integration & Intel Synthesis
        </p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto py-2">
        {NAV_ITEMS.map((item, i) => {
          if ("type" in item && item.type === "divider") {
            return <hr key={i} className="my-2 border-gray-800" />;
          }
          if (!("href" in item)) return null;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-4 py-2 text-sm transition-colors",
                active
                  ? "bg-gray-800 text-amber-400 border-r-2 border-amber-400"
                  : "text-gray-400 hover:text-gray-200 hover:bg-gray-800/50"
              )}
            >
              <NavIcon name={item.icon} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Status */}
      <div className="p-3 border-t border-gray-800 text-xs text-gray-500">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
          System Online
        </div>
      </div>
    </aside>
  );
}
