import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatTimeAgo(dateStr: string): string {
  const now = Date.now();
  // The API sends UTC times without a zone marker
  const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(dateStr);
  const date = new Date(hasZone ? dateStr : dateStr.replace(" ", "T") + "Z").getTime();
  const diff = now - date;
  const minutes = Math.floor(diff / 60000);
  const hours = Math.floor(diff / 3600000);
  const days = Math.floor(diff / 86400000);

  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  if (hours < 24) return `${hours}h ago`;
  return `${days}d ago`;
}

export const MODULE_COLORS: Record<string, string> = {
  crisis: "#ef4444",
  actors: "#f97316",
  social: "#eab308",
  finint: "#22c55e",
  orbat: "#14b8a6",
  masint: "#06b6d4",
  supply_chain: "#3b82f6",
  sigint: "#6366f1",
  crypto: "#8b5cf6",
  disinfo: "#ec4899",
  geospatial: "#64748b",
  maritime: "#0ea5e9",
  wmd: "#a3e635",
  counterintel: "#f43f5e",
  flights: "#38bdf8",
};

export const MODULE_LABELS: Record<string, string> = {
  crisis: "Crisis Early Warning",
  actors: "Actor Networks",
  social: "Social Influence",
  finint: "Financial Intel",
  orbat: "Order of Battle",
  masint: "MASINT Sensors",
  supply_chain: "Supply Chain",
  sigint: "SIGINT Radio",
  crypto: "Crypto Monitoring",
  disinfo: "Disinformation",
  geospatial: "Geospatial",
  maritime: "Maritime",
  wmd: "WMD/CBRNE",
  counterintel: "Counterintelligence",
  flights: "Flight Tracking",
};

export const SEVERITY_COLORS: Record<number, string> = {
  1: "#64748b",
  2: "#eab308",
  3: "#f97316",
  4: "#ef4444",
  5: "#dc2626",
};

export const TIER_COLORS: Record<string, string> = {
  low: "#22c55e",
  medium: "#eab308",
  high: "#f97316",
  critical: "#ef4444",
};
