const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchAPI<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    throw new Error(`API error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}

// Dashboard
export const getDashboard = () => fetchAPI<DashboardStats>("/api/dashboard");

// Entities
export const getEntities = (params?: Record<string, string>) => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return fetchAPI<Entity[]>(`/api/entities${qs}`);
};
export const getEntityGraph = (id: number, depth = 2) =>
  fetchAPI<GraphData>(`/api/entities/${id}/graph?depth=${depth}`);

// Signals
export const getSignals = (params?: Record<string, string>) => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return fetchAPI<Signal[]>(`/api/signals${qs}`);
};

// Alerts
export const getAlerts = (params?: Record<string, string>) => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return fetchAPI<Alert[]>(`/api/alerts${qs}`);
};
export const updateAlertStatus = (id: number, status: string) =>
  fetchAPI<Alert>(`/api/alerts/${id}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });

// Reports
export const getReports = (params?: Record<string, string>) => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return fetchAPI<Report[]>(`/api/reports${qs}`);
};
export const generateReport = (body: ReportGenerateRequest) =>
  fetchAPI<Report>("/api/reports/generate", {
    method: "POST",
    body: JSON.stringify(body),
  });
export const generateFullReport = (body: FullIntelReportRequest) =>
  fetchAPI<Report>("/api/reports/generate-full", {
    method: "POST",
    body: JSON.stringify(body),
  });

// Feeds
export const getFeedStatus = () => fetchAPI<Record<string, FeedStatus>>("/api/feeds/status");
export const toggleFeed = (name: string, enabled: boolean) =>
  fetchAPI(`/api/feeds/${name}/toggle?enabled=${enabled}`, { method: "POST" });

// Health
export const getHealth = () => fetchAPI<HealthStatus>("/api/health");

// Integrations
export const getIntegrationStatus = () => fetchAPI<Record<string, IntegrationInfo>>("/api/integrations/status");
export const getSigmaRules = () => fetchAPI<SigmaRulesResponse>("/api/integrations/sigma/rules");
export const sigmaReload = () => fetchAPI<{ loaded: number; total: number }>("/api/integrations/sigma/reload", { method: "POST" });
export const sigmaScan = (module = "") =>
  fetchAPI<SigmaScanResult>(`/api/integrations/sigma/scan${module ? `?module=${module}` : ""}`, { method: "POST" });
export const getYaraRules = () => fetchAPI<YaraRulesResponse>("/api/integrations/yara/rules");
export const yaraReload = () => fetchAPI<{ loaded: number; total: number }>("/api/integrations/yara/reload", { method: "POST" });
export const yaraScan = (module = "") =>
  fetchAPI<YaraScanResult>(`/api/integrations/yara/scan${module ? `?module=${module}` : ""}`, { method: "POST" });
export const getMaltegoConfig = () => fetchAPI<MaltegoConfig>("/api/integrations/maltego/config");
export const getGeoServerHealth = () => fetchAPI<{ status: string; version?: string }>("/api/integrations/geoserver/health");
export const getGeoServerLayers = () => fetchAPI<{ name: string; href: string }[]>("/api/integrations/geoserver/layers");
export const getMetabaseHealth = () => fetchAPI<{ status: string }>("/api/integrations/metabase/health");
export const getMetabaseDashboards = () => fetchAPI<MetabaseDashboard[]>("/api/integrations/metabase/dashboards");
export const getMetabaseGuide = () => fetchAPI<MetabaseGuide>("/api/integrations/metabase/guide");

// Types
export interface DashboardStats {
  total_entities: number;
  total_signals: number;
  total_alerts: number;
  alerts_by_tier: Record<string, number>;
  signals_by_module: Record<string, number>;
  recent_alerts: Alert[];
  feed_status: Record<string, string>;
  threat_level: number;
}

export interface Entity {
  id: number;
  name: string;
  entity_type: string;
  aliases: string[];
  metadata: Record<string, unknown>;
  module_source: string;
  first_seen: string;
  last_seen: string;
  created_at: string;
}

export interface Signal {
  id: number;
  module: string;
  category: string;
  severity: number;
  location: string;
  lat: number | null;
  lon: number | null;
  timestamp: string;
  summary: string;
  raw_data: Record<string, unknown>;
  entity_ids: number[];
  feed_source: string;
  created_at: string;
}

export interface Alert {
  id: number;
  module: string;
  alert_type: string;
  risk_score: number;
  risk_tier: string;
  description: string;
  entity_ids: number[];
  signal_ids: number[];
  status: string;
  created_at: string;
}

export interface Report {
  id: number;
  module: string;
  title: string;
  content_md: string;
  ai_generated: boolean;
  entity_ids: number[];
  created_at: string;
}

export interface FeedStatus {
  name: string;
  enabled: boolean;
  status: string;
  last_fetch: string | null;
  signal_count: number;
  error_message: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface GraphNode {
  id: number;
  name: string;
  type: string;
  module: string;
}

export interface GraphEdge {
  source: number;
  target: number;
  type: string;
  confidence: number;
}

export interface ReportGenerateRequest {
  module?: string;
  focus?: string;
  include_modules?: string[];
  time_window_hours?: number;
}

export interface FullIntelReportRequest {
  title?: string;
  area_topic?: string;
  time_window_hours?: number;
  forecast_horizon?: string;
  kiq_1?: string;
  kiq_2?: string;
  kiq_3?: string;
  kiq_4?: string;
  kiq_5?: string;
  decision_dod?: string;
  decision_tactical?: string;
  decision_investor?: string;
  decision_executive?: string;
  constraints?: string;
  geographic_scope?: string;
  emphasis?: string[];
  include_modules?: string[];
}

export interface HealthStatus {
  status: string;
  version: string;
  feeds: Record<string, string>;
  websocket_connections: number;
}

export interface IntegrationInfo {
  configured: boolean;
  url?: string | null;
  type?: string;
  rule_count?: number;
  native?: boolean;
}

export interface SigmaRulesResponse {
  rules: { id: string; title: string; level: string; description: string; tags: string[] }[];
  total: number;
}

export interface SigmaScanResult {
  scanned: number;
  matches: number;
  results: { signal: Record<string, unknown>; matched_rules: Record<string, unknown>[]; highest_level: string }[];
}

export interface YaraRulesResponse {
  rules: { name: string; native?: boolean; source_hash?: string; pattern_count?: number }[];
  total: number;
  native: boolean;
}

export interface YaraScanResult {
  scanned: number;
  matches: number;
  results: { signal: Record<string, unknown>; yara_matches: Record<string, unknown>[] }[];
}

export interface MaltegoConfig {
  transforms: { name: string; display: string; description: string; url: string }[];
  settings: { api_base: string; version: string };
}

export interface MetabaseDashboard {
  id: number;
  name: string;
  description: string;
  collection_id: number | null;
  created_at: string;
}

export interface MetabaseGuide {
  steps: string[];
  suggested_dashboards: { name: string; tables?: string[]; charts?: string[]; description?: string }[];
  key_tables: string[];
}

// WMD / CBRNE
export const getWmdFacilities = () => fetchAPI<WmdFacility[]>("/api/modules/wmd/facilities");
export const getWmdIndicators = (facilityId?: number) => {
  const qs = facilityId ? `?facility_id=${facilityId}` : "";
  return fetchAPI<WmdIndicator[]>(`/api/modules/wmd/indicators${qs}`);
};

export interface WmdFacility {
  id: number;
  name: string;
  facility_type: string;
  country: string;
  lat: number | null;
  lon: number | null;
  status: string;
  risk_score: number;
  threat_level: string;
  last_activity: string | null;
  monitoring_priority: number;
  notes: string;
}

export interface WmdIndicator {
  id: number;
  facility_id: number | null;
  indicator_type: string;
  facility_type: string;
  description: string;
  confidence: number;
  severity: number;
  country: string;
  status: string;
  detected_at: string;
}

// Counterintelligence
export const getCounterIntelPersonnel = () =>
  fetchAPI<CounterIntelPerson[]>("/api/modules/counterintel/personnel");
export const getCounterIntelLogs = (params?: Record<string, string>) => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return fetchAPI<CounterIntelLog[]>(`/api/modules/counterintel/access-logs${qs}`);
};

export interface CounterIntelPerson {
  id: number;
  user_id: string;
  name: string;
  department: string;
  clearance: string;
  risk_score: number;
  alert_count: number;
  last_activity: string | null;
}

export interface CounterIntelLog {
  id: number;
  user_id: string;
  event_type: string;
  status: string;
  asset_id: string;
  asset_path: string;
  bytes_out: number;
  flagged: boolean;
  timestamp: string;
}

// SAT (Structured Analytic Techniques)
export const runACH = (body: ACHRequest) =>
  fetchAPI<Report>("/api/reports/ach", { method: "POST", body: JSON.stringify(body) });
export const runKeyAssumptionsCheck = (body: KeyAssumptionsCheckRequest) =>
  fetchAPI<Report>("/api/reports/key-assumptions-check", { method: "POST", body: JSON.stringify(body) });
export const generateBLUFBrief = (body: BLUFBriefRequest) =>
  fetchAPI<Report>("/api/reports/generate-bluf", { method: "POST", body: JSON.stringify(body) });

export interface ACHRequest {
  hypotheses: string[];
  context?: string;
  include_modules?: string[];
  time_window_hours?: number;
}

export interface KeyAssumptionsCheckRequest {
  assessment: string;
  include_modules?: string[];
  time_window_hours?: number;
}

export interface BLUFBriefRequest {
  module?: string;
  focus?: string;
  include_modules?: string[];
  time_window_hours?: number;
}
