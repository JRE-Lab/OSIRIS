# OSIRIS Changelog

## v1.4.0 (2026-02-24) — WMD/CBRNE + Counterintelligence + SAT/BLUF Integration

### New Intelligence Modules (2)
- **WMD/CBRNE Proliferation Tracking** — Facility monitoring, I&W indicators (7 types), dual-use keyword scanner, threat-level classification, country risk assessment
- **Counterintelligence / Insider Threat Detection** — 7-rule anomaly engine (failed logins, off-hours access, high-volume file access, clearance violations, unapproved access, large transfers, USB exfiltration correlation), composite user risk scoring

### Structured Analytic Techniques (SAT)
- **Analysis of Competing Hypotheses (ACH)** — AI-powered consistency matrix across multiple hypotheses with evidence weighting
- **Key Assumptions Check (KAC)** — Identifies linchpin assumptions, evaluates vulnerability, suggests collection priorities
- **BLUF Intelligence Briefs** — IC-standard Bottom Line Up Front format with confidence levels, evidence basis, alternative hypotheses, and indicator watchlists

### WMD Cross-Module Signal Tagging
- GDELT and RSS feeds now auto-tag articles containing WMD/CBRNE keywords (20 keywords: nuclear, centrifuge, uranium, missile test, nerve agent, etc.)
- Tagged articles duplicated to `wmd` module as `proliferation_intel` signals with severity floor of 3
- Enables WMD dashboard to receive real-time open-source proliferation intelligence

### Seed Data
- 8 WMD facilities (Natanz, Yongbyon, Parchin, Al-Muthanna, Sanumdong, Khushab, Wuhan IoV, Shahid Hemmat)
- 10 I&W indicators across procurement, construction, testing, transport, personnel, emissions, financial
- 7 proliferation intel signals
- 8 counterintel personnel with risk scores (5-85)
- ~700 access log events including anomalous patterns for insider threat detection demos

### New Database Tables (4)
- `wmd_facilities` — 13 columns (name, type, country, coordinates, risk score, threat level, monitoring priority)
- `wmd_indicators` — 11 columns (facility FK, indicator type, confidence, severity, status)
- `counterintel_personnel` — 9 columns (user ID, clearance, department, risk score, alert count)
- `counterintel_access_logs` — 10 columns (event type, asset path, bytes out, flagged, timestamp)

### New API Endpoints (7)
- `GET /api/modules/wmd/facilities` — All monitored WMD facilities
- `GET /api/modules/wmd/indicators` — I&W indicators (filterable by facility)
- `GET /api/modules/counterintel/personnel` — Personnel risk roster
- `GET /api/modules/counterintel/access-logs` — Access logs (filter by user, flagged only)
- `POST /api/reports/ach` — Run ACH analysis
- `POST /api/reports/key-assumptions-check` — Run Key Assumptions Check
- `POST /api/reports/generate-bluf` — Generate IC-standard BLUF brief

### New Frontend Pages (2)
- `/wmd` — WMD dashboard: facility table, I&W indicator panel, signal feed, threat summary cards
- `/counterintel` — Counterintel dashboard: personnel risk table, access log viewer, insider threat alerts

### Files Created (7)
- `backend/modules/wmd/__init__.py`, `backend/modules/wmd/tracking.py`
- `backend/modules/counterintel/__init__.py`, `backend/modules/counterintel/detection.py`
- `backend/seed_data.py`
- `frontend/src/app/wmd/page.tsx`, `frontend/src/app/counterintel/page.tsx`

### Files Modified (8)
- `backend/core/database.py` — 4 new ORM models
- `backend/core/ai_engine.py` — 3 new AI methods (ACH, KAC, BLUF)
- `backend/core/schemas.py` — 3 new Pydantic schemas
- `backend/api/routes/modules.py` — 4 new WMD/CI route endpoints
- `backend/api/routes/reports.py` — 3 new SAT/BLUF endpoints
- `backend/feeds/gdelt_feed.py` — WMD keyword cross-module tagging
- `backend/feeds/rss_feed.py` — WMD keyword cross-module tagging
- `frontend/src/lib/api.ts` — WMD, CI, SAT API functions + interfaces

### Build Stats
- Frontend: 22 pages compiled (Next.js 16)
- Backend: 98+ routes (91 + 7 new)
- Intelligence modules: 14 (12 + WMD + Counterintel)
- SAT methods: 3 (ACH, KAC, BLUF)
- Version: 1.4.0

---

## v1.3.0 (2026-02-24) — Interactive Flight Map + Live Module Dashboards

### Flight Tracking Overhaul
- **FlightMap component** — Custom Leaflet map with SVG plane icons rotated by heading
- **Altitude-based coloring** — Ground (yellow), <FL100 (green), FL100-250 (cyan), FL250-350 (blue), >FL350 (purple)
- **Projected flight paths** — Haversine-based dashed lines showing aircraft direction (30-150km ahead)
- **Click-to-select sync** — Map markers and flight register table share selection state
- **OpenSky module consolidation** — ADS-B data moved from SIGINT to flights module, all flight data under one query
- **Flight register table** — Route column, ADS-B/FAA source badges, altitude color-coding, callsign search

### Social Intelligence Page (Rewritten)
- Live Reddit + Twitter/X feed with engagement metrics (upvotes, comments, retweets, likes)
- Source badges, subreddit breakdown panel, platform filtering
- Search across all social signals, auto-refresh every 60s

### Financial Intelligence Page (Rewritten)
- OFAC sanctions monitoring with program breakdown (SDGT, IRAN, DPRK, CYBER2 highlighting)
- Entity type analysis (individual, entity, vessel), detection stats
- Tabbed view: All Signals / Sanctions Only / Alerts

### Crypto Monitor Page (Rewritten)
- Live CoinGecko price tickers with 24h change %, volume, market cap
- Coin-specific colors (BTC orange, ETH blue, XMR orange, ZEC gold)
- Volatility alerts, signal history with category badges

### Supply Chain Risk Page (Rewritten)
- Risk assessment model visualization with progress bars (5 weighted factors)
- Geographic exposure panel with HIGH RISK badges (Iran, Russia, North Korea, Syria, Cuba, Belarus, Venezuela)
- Sanctions programs breakdown, signal feed with SDN badges

### Bug Fixes
- Fixed React 19 strict typing: `unknown` type `&&` JSX pattern → ternary `? : null` in finint + supply-chain pages

### Files Modified
- `backend/feeds/opensky_feed.py` — module "sigint" → "flights"
- `frontend/src/components/FlightMap.tsx` — NEW
- `frontend/src/app/flights/page.tsx` — REWRITTEN
- `frontend/src/app/social/page.tsx` — REWRITTEN
- `frontend/src/app/finint/page.tsx` — REWRITTEN
- `frontend/src/app/crypto/page.tsx` — REWRITTEN
- `frontend/src/app/supply-chain/page.tsx` — REWRITTEN

---

## v1.2.0 (2026-02-24) — Full Integration Buildout (10 External Tools)

### New Integrations
- **Maltego CE** — Local Transform Server for entity graph queries (3 transform endpoints)
- **Sigma Rules** — YAML rule parser + detection engine for signal scanning
- **YARA** — Pattern matching engine (native yara-python + regex fallback)
- **GeoServer** — WMS/WFS tile server client (layer management, Leaflet config, feature queries)
- **Metabase** — Analytics dashboard connector (dashboards, cards, OSIRIS DB setup)

### Integration API Expansion
- Integration router: 10 → 37 endpoints
- Maltego: `/maltego/config`, `/maltego/search`, `/maltego/relationships`, `/maltego/signals`
- Sigma: `/sigma/rules` (CRUD), `/sigma/scan`, `/sigma/reload`
- YARA: `/yara/rules` (CRUD), `/yara/scan`, `/yara/scan-text`, `/yara/reload`
- GeoServer: `/geoserver/health`, `/geoserver/layers`, `/geoserver/wms-url`, `/geoserver/wfs/{layer}`
- Metabase: `/metabase/health`, `/metabase/dashboards`, `/metabase/cards`, `/metabase/setup-osiris`, `/metabase/guide`

### Infrastructure
- Sigma rules auto-loaded from `data/sigma_rules/` on startup
- YARA rules auto-loaded from `data/yara_rules/` on startup
- 7 new config settings (GeoServer URL/auth/workspace, Metabase URL/auth)
- Version bumped to 1.1.0

### Build Stats
- Backend: 91 routes
- Integration endpoints: 37
- Total integrations: 10

---

## v1.1.0 (2026-02-24) — Full Feature Buildout (Tiers 1-4)

### Intelligence Report Builder
- Full-form multi-audience intelligence report generator on /reports page
- 5 Key Intelligence Questions (KIQs), 4 audience-specific decision support fields
- 10 emphasis toggle pills, module selection, geographic scope
- Generates 3,000-5,000 word BLUF-formatted reports with annexes via Claude AI
- Backend: `POST /api/reports/generate-full` + `FullIntelReportRequest` schema

### OFAC/SDN Sanctions Feed
- Daily fetch of Treasury.gov public SDN CSV (no API key needed)
- SHA-256 change detection (only reprocess when list updates)
- First-run summary mode (avoids flooding 1000+ signals)
- Emits to both `finint` and `supply_chain` modules

### Tier 1 — Real AIS + PostgreSQL
- AIS feed rewritten: real AISStream.io WebSocket when `AISSTREAM_API_KEY` set, demo fallback
- WebSocket auto-reconnect, 500-message buffer cap, PositionReport + ShipStaticData parsing
- PostgreSQL support: set `DATABASE_URL=postgresql+asyncpg://...` in .env

### Tier 2 — External Tool Integrations (`backend/integrations/`)
- MISP client (event search, attribute search, alert export)
- OpenCTI client (GraphQL — indicators, threat actors, STIX bundles)
- Shodan client (host lookup, search, DNS resolve, exploit search)
- TheHive client (case/alert creation, OSIRIS alert export)
- SpiderFoot client (scan start/status/results)
- Integration status API: `GET /api/integrations/status`
- All clients: graceful degradation when not configured

### Tier 3 — Production Hardening
- **JWT Authentication**: File-based user store, HMAC-SHA256 tokens, 7-day expiry, admin/analyst roles
  - Default admin: `admin` / `osiris-admin`
  - Disabled by default (`AUTH_ENABLED=false`)
- **Audit Logging**: JSONL append-only trail at `data/audit.jsonl`
- **Rate Limiting**: 120 req/min per IP, Starlette middleware, HTTP 429
- **Webhook Alerting**: Slack, Discord, and SMTP email notifications
  - Email only fires for critical/high tier
- **Backup System**: Timestamped SQLite backups, 10-backup rotation, scheduled every 6h
- **Admin API**: `GET /api/admin/audit`, backup management, user management

### Tier 4 — Advanced Capabilities
- **Telegram Feed**: Telethon-based channel monitoring, demo fallback, keyword severity boost
- **Sentinel-2 Feed**: Copernicus CDSE catalog search, ROI-based imagery monitoring, 6h interval
- **RTL-SDR WebSocket**: Real-time spectrum streaming, 1024-point FFT, demo mode with synthetic FM/ADS-B
  - `WS /ws/sdr` for live spectrum data
  - REST API: start/stop/frequency/status
- **Multi-Language NLP**: Claude-powered translation + sentiment analysis
  - `POST /api/translate`, `POST /api/analyze-sentiment`

### Build Stats
- Frontend: 21 pages compiled (Next.js 16.1.6)
- Backend: All Python imports clean
- Total API endpoints: 50+
- Total feeds: 12+

---

## v1.0.0 (2026-02-24) — Initial Release

### Core Platform
- FastAPI backend with async SQLAlchemy + SQLite
- Next.js 16 frontend with 19 pages
- WebSocket real-time signal push
- Event bus for cross-module correlation
- Claude AI integration (entity extraction, threat briefs, anomaly analysis)

### Intelligence Modules (12)
- Crisis Early Warning — weighted indicator scoring
- Actor Networks — entity resolution with fuzzy matching
- Social Influence — directed graph + centrality metrics
- Financial Intel — structuring, round-tripping, jurisdiction detection
- Order of Battle — capability matrix with confidence tracking
- MASINT Sensors — full DSP pipeline (preprocess -> features -> classifier)
- Supply Chain — weighted risk model (5 factors)
- SIGINT Radio — 11 frequency band detection
- Crypto Monitor — BTC/ETH address parsing + risk scoring
- Disinformation — propagation graph + engagement ranking
- Geospatial — ROI manager with bbox queries
- Maritime — vessel tracking with anomaly detection (speed, AIS gaps, restricted areas)
- Flight Tracking — live ADS-B positions

### Data Feeds (8+)
- RSS aggregator (BBC, NYT, configurable)
- GDELT 2.0 Document API (global events)
- OpenSky Network (live aircraft ADS-B — 4500+ positions)
- AIS Maritime (50 demo vessels on shipping lanes)
- CoinGecko (BTC/ETH/XMR/ZEC real-time)
- Reddit (public JSON, 5 subreddits)
- FAA Flight Tracker (US domestic)
- NewsAPI (requires key)
- Twitter/X (requires key)

### Dashboard Features
- 3D interactive globe (Three.js/Globe.gl) with thermal heatmap overlay
- Leaflet maps with dark CartoDB tiles
- Composite threat level gauge
- Signal-by-module activity grid
- Real-time alert feed
- WebSocket live connection indicator

### API
- 36 REST endpoints across 6 route groups
- WebSocket channels: dashboard, signals, alerts
- Signal filtering: module, category, severity, location, time window

### Infrastructure
- SQLite database with 15 tables
- APScheduler for feed scheduling
- AI budget tracking ($5/day default)
- Feed management (register, toggle, status)
- Automatic initial data fetch on startup
