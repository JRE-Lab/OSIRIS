# OSIRIS — Operational Signal Integration, Reporting & Intelligence Synthesis

> Real-time intelligence fusion from 14 modules, 12+ live data feeds, AI-powered analysis, Structured Analytic Techniques (ACH, KAC, BLUF), 10 external tool integrations, and interactive 3D globe visualization.

## Quick Start

### Prerequisites
- Python 3.11+ with pip
- Node.js 20+ with npm
- (Optional) Anthropic API key for AI analysis
- (Optional) RTL-SDR dongle for SIGINT

### One-Click Start (Windows)
```
Double-click start.bat
```

### Manual Start

1. **Install**
```bash
cd OSIRIS
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

2. **Configure**
```bash
cp .env.example .env
# Edit .env with your API keys (all optional — demo data works without keys)
```

3. **Run**
```bash
# Terminal 1: Backend
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Frontend
cd frontend && npm run dev
```

4. **Open** http://localhost:3004

## Architecture

```
OSIRIS/
├── backend/
│   ├── core/             # Database, AI, auth, audit, webhooks, backup, config
│   ├── modules/          # 14 intelligence domain modules
│   ├── feeds/            # 12+ real-time data ingestion pipelines
│   ├── integrations/     # MISP, OpenCTI, Shodan, TheHive, SpiderFoot
│   ├── api/routes/       # REST + WebSocket endpoints (50+)
│   └── main.py           # FastAPI entry point
├── frontend/             # Next.js 16 React dashboard
│   ├── app/              # 22+ pages (App Router)
│   ├── components/       # Globe, Maps, FlightMap, Sidebar
│   └── lib/              # API client, WebSocket, utils
└── data/                 # SQLite DB + backups + audit log
```

## Intelligence Modules (14)

| Module | Description | Data Sources |
|--------|-------------|-------------|
| Crisis Early Warning | Weighted indicator scoring, signal fusion | RSS, GDELT, NewsAPI |
| Actor Networks | Entity resolution, relationship mapping | AI extraction, manual |
| Social Influence | Live Reddit/Twitter feed, engagement metrics, community detection | Reddit, Twitter/X, Telegram |
| Financial Intel | OFAC sanctions monitoring, program breakdown, entity analysis | OFAC SDN, manual import |
| Order of Battle | Capability matrix, confidence tracking | Manual assessments |
| MASINT Sensors | DSP pipeline, signal classification | RTL-SDR (optional) |
| Supply Chain | Weighted risk model, geographic exposure, sanctions cross-ref | OFAC, manual |
| SIGINT Radio | Service band detection, frequency spectrum | RTL-SDR (optional) |
| Crypto Monitor | Live price tickers, volatility alerts, blockchain risk scoring | CoinGecko, Etherscan |
| Disinformation | Propagation graphs, narrative tracking | RSS, Reddit, GDELT |
| Geospatial | Change detection, ROI monitoring | Sentinel-2, Leaflet maps |
| Maritime | Vessel tracking, AIS anomaly detection | AISStream.io, demo vessels |
| Flight Tracking | Interactive map with plane icons, projected paths, altitude coloring | OpenSky Network, FAA |
| WMD/CBRNE | Facility monitoring, I&W indicators, dual-use scanning, threat classification | GDELT, RSS (auto-tagged), seed data |
| Counterintelligence | Insider threat detection (7 rules), personnel risk scoring, access log analysis | Seed data, manual import |

## Live Data Feeds (12+)

| Feed | Source | Interval | API Key? |
|------|--------|----------|----------|
| RSS | BBC/NYT configurable | 5 min | No |
| GDELT | GDELT 2.0 Document API | 15 min | No |
| OpenSky | Aircraft ADS-B positions | 60 sec | No |
| AIS Maritime | AISStream.io WebSocket | 30 sec | Optional (demo available) |
| CoinGecko | BTC/ETH/XMR/ZEC prices | 2 min | No |
| Reddit | r/worldnews, r/OSINT, etc. | 10 min | No |
| FAA Flights | US domestic aircraft | 45 sec | No |
| OFAC SDN | Treasury.gov sanctions list | 24 hours | No |
| Telegram | Public channel monitoring | 5 min | Yes (free) |
| Sentinel-2 | Copernicus satellite imagery | 6 hours | Yes (free) |
| NewsAPI | Breaking news headlines | 30 min | Yes |
| Twitter/X | OSINT keyword monitoring | 5 min | Yes |

## External Integrations (10)

| Tool | Capability | Setup |
|------|-----------|-------|
| MISP | Threat intelligence sharing, event search | Set MISP_URL + MISP_API_KEY |
| OpenCTI | Cyber threat intel, STIX bundles | Set OPENCTI_URL + OPENCTI_API_KEY |
| Shodan | Internet device search, exploit lookup | Set SHODAN_API_KEY |
| TheHive | Incident response, case management | Set THEHIVE_URL + THEHIVE_API_KEY |
| SpiderFoot | OSINT automation, scan management | Set SPIDERFOOT_URL + SPIDERFOOT_API_KEY |
| Maltego CE | Entity graph transforms (local XML server) | No config needed — always available |
| Sigma Rules | YAML detection rules for signal scanning | Drop .yml files in data/sigma_rules/ |
| YARA | Pattern matching for threat detection | Drop .yar files in data/yara_rules/ |
| GeoServer | WMS/WFS tile server for geospatial layers | Set GEOSERVER_URL + credentials |
| Metabase | SQL analytics dashboard for OSIRIS data | Set METABASE_URL + credentials |

## Production Features

- **JWT Authentication** — Admin/analyst roles, 7-day tokens (default: disabled)
- **Rate Limiting** — 120 req/min per IP
- **Audit Logging** — JSONL append-only trail
- **Webhook Alerts** — Slack, Discord, SMTP email
- **Database Backup** — Automated every 6h, 10-backup rotation
- **AI Reports** — Quick briefs, BLUF briefs, ACH, KAC, full 3,000-5,000 word intelligence assessments
- **RTL-SDR Streaming** — WebSocket spectrum data with demo mode
- **Multi-Language NLP** — Translation + sentiment analysis via Claude

## Structured Analytic Techniques (SAT)

| Technique | Endpoint | Description |
|-----------|----------|-------------|
| ACH | `POST /api/reports/ach` | Analysis of Competing Hypotheses — consistency matrix across hypotheses with evidence weighting |
| KAC | `POST /api/reports/key-assumptions-check` | Key Assumptions Check — identifies linchpin assumptions, evaluates vulnerability |
| BLUF | `POST /api/reports/generate-bluf` | IC-standard Bottom Line Up Front brief with confidence levels and indicators |

## API Endpoints (55+)

### Core
- `GET /api/dashboard` — Aggregated stats + threat level
- `GET /api/signals` — Signal feed (filter by module, severity, location)
- `GET /api/entities` — Cross-module entity search
- `GET /api/alerts` — Active alerts by risk
- `GET /api/feeds/status` — All feed health
- `GET /api/health` — System health

### Reports & SAT
- `POST /api/reports/generate` — AI-generated threat brief
- `POST /api/reports/generate-full` — Full multi-audience intelligence report
- `POST /api/reports/generate-bluf` — IC-standard BLUF brief
- `POST /api/reports/ach` — Analysis of Competing Hypotheses
- `POST /api/reports/key-assumptions-check` — Key Assumptions Check

### WMD / CBRNE
- `GET /api/modules/wmd/facilities` — Monitored WMD facilities
- `GET /api/modules/wmd/indicators` — I&W indicators (filter by facility)

### Counterintelligence
- `GET /api/modules/counterintel/personnel` — Personnel risk roster
- `GET /api/modules/counterintel/access-logs` — Access logs (filter by user, flagged)

### Auth & Admin
- `POST /api/auth/login` — JWT login
- `GET /api/auth/me` — Current user
- `GET /api/admin/audit` — Audit log
- `POST /api/admin/backups` — Create backup

### Integrations
- `GET /api/integrations/status` — All 10 integration health statuses
- `GET /api/integrations/shodan/host/{ip}` — Shodan host lookup
- `GET /api/integrations/misp/events` — MISP event search
- `GET /api/integrations/opencti/indicators` — OpenCTI indicators
- `GET /api/integrations/maltego/search?value=X` — Maltego entity transform (XML)
- `GET /api/integrations/sigma/rules` — List Sigma rules
- `POST /api/integrations/sigma/scan` — Scan signals against Sigma rules
- `GET /api/integrations/yara/rules` — List YARA rules
- `POST /api/integrations/yara/scan` — Scan signals against YARA rules
- `GET /api/integrations/geoserver/layers` — GeoServer layer listing
- `GET /api/integrations/metabase/dashboards` — Metabase dashboard listing
- `GET /api/integrations/metabase/guide` — Metabase setup guide

### Advanced
- `POST /api/translate` — Detect language + translate
- `POST /api/analyze-sentiment` — Sentiment + threat analysis
- `WS /ws/dashboard` — Real-time signal push
- `WS /ws/sdr` — RTL-SDR spectrum stream

## Configuration (.env)

All API keys are optional. The system works with demo/free data sources.

| Variable | Required | Description |
|----------|----------|-------------|
| **AI** | | |
| ANTHROPIC_API_KEY | Optional | Claude AI for entity extraction + reports |
| AI_DAILY_BUDGET_USD | — | Daily AI spend limit (default: $5) |
| **Data Feeds** | | |
| NEWSAPI_KEY | Optional | newsapi.org headlines |
| TWITTER_BEARER_TOKEN | Optional | X/Twitter search |
| AISSTREAM_API_KEY | Optional | Real AIS vessel data (free key from aisstream.io) |
| ETHERSCAN_API_KEY | Optional | Ethereum blockchain |
| FRED_API_KEY | Optional | Economic indicators |
| TELEGRAM_API_ID | Optional | Telegram monitoring (free from my.telegram.org) |
| TELEGRAM_API_HASH | Optional | Telegram monitoring |
| COPERNICUS_USERNAME | Optional | Sentinel-2 imagery (free from dataspace.copernicus.eu) |
| COPERNICUS_PASSWORD | Optional | Sentinel-2 imagery |
| **Integrations** | | |
| MISP_URL / MISP_API_KEY | Optional | MISP threat intel platform |
| OPENCTI_URL / OPENCTI_API_KEY | Optional | OpenCTI cyber threat intel |
| SHODAN_API_KEY | Optional | Shodan device search |
| THEHIVE_URL / THEHIVE_API_KEY | Optional | TheHive incident response |
| SPIDERFOOT_URL / SPIDERFOOT_API_KEY | Optional | SpiderFoot OSINT |
| GEOSERVER_URL | Optional | GeoServer WMS/WFS tile server |
| GEOSERVER_USERNAME / PASSWORD | Optional | GeoServer auth (default: admin/geoserver) |
| METABASE_URL | Optional | Metabase analytics dashboard |
| METABASE_USERNAME / PASSWORD | Optional | Metabase auth |
| **Webhooks** | | |
| WEBHOOK_SLACK_URL | Optional | Slack alert notifications |
| WEBHOOK_DISCORD_URL | Optional | Discord alert notifications |
| WEBHOOK_EMAIL_SMTP | Optional | SMTP server for email alerts |
| **Security** | | |
| AUTH_ENABLED | Optional | Enable JWT auth (default: false) |
| SECRET_KEY | Optional | JWT signing key |
| **Database** | | |
| DATABASE_URL | Optional | PostgreSQL: `postgresql+asyncpg://user:pass@host/db` |
| **Hardware** | | |
| RTL_SDR_ENABLED | Optional | Live radio capture with RTL-SDR dongle |

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy (async), SQLite/PostgreSQL, APScheduler, Anthropic SDK
- **Frontend**: Next.js 16, React 19, TypeScript, Tailwind CSS, Three.js/Globe.gl, Leaflet, Recharts
- **Real-time**: WebSocket (native), Event Bus (pub/sub)
- **Security**: JWT (HMAC-SHA256), rate limiting, audit logging
- **Integrations**: MISP, OpenCTI, Shodan, TheHive, SpiderFoot, Maltego CE, Sigma, YARA, GeoServer, Metabase

## Default Credentials

When `AUTH_ENABLED=true`:
- **Username**: `admin`
- **Password**: `osiris-admin`
- Change immediately after first login.

## License

Private — JRE-Lab
