# OSIRIS — Project Memory

> This file is loaded at the start of each Claude Code session to provide context.

## Quick Reference
- **Project**: OSIRIS — Operational Signal Integration, Reporting & Intelligence Synthesis
- **Version**: v1.4.0 (2026-02-24)
- **Local path**: C:\Users\jrell\OneDrive\Desktop\OSIRIS v1.0.0\OSIRIS
- **Backend**: Python FastAPI on port 8000
- **Frontend**: Next.js 16 on port 3004
- **Database**: SQLite at data/osiris.db (upgradeable to PostgreSQL)
- **Auth**: JWT disabled by default (AUTH_ENABLED=false). Default admin: admin / osiris-admin

## Architecture
- `backend/main.py` — FastAPI app, feed registration, WebSocket, lifespan, rate limiter, backup scheduler
- `backend/core/` — database.py (19 ORM models), ai_engine.py (Claude + ACH/KAC/BLUF), event_bus.py, config.py, schemas.py, auth.py (JWT), audit.py, rate_limit.py, webhooks.py, backup.py, translator.py
- `backend/modules/` — 14 intelligence modules (crisis, actors, social, finint, orbat, masint, supply_chain, sigint, crypto, disinfo, geospatial, maritime, wmd, counterintel)
- `backend/feeds/` — 12+ feeds (rss, gdelt, ais, opensky, coingecko, reddit, faa_flights, newsapi, twitter, ofac, telegram, sentinel)
- `backend/integrations/` — 10 external tool clients (misp, opencti, shodan, thehive, spiderfoot, maltego, sigma, yara, geoserver, metabase)
- `backend/api/routes/` — dashboard, entities, signals, alerts, reports, modules, feeds, integrations, auth, admin
- `frontend/src/app/` — 22+ pages (incl. /wmd, /counterintel)
- `frontend/src/components/` — GlobeView.tsx (3D globe), LeafletMap.tsx (maps), FlightMap.tsx (plane icons + paths), Sidebar.tsx

## Active Feeds
| Feed | Status | Interval | Notes |
|------|--------|----------|-------|
| rss | LIVE | 5min | BBC + NYT world news |
| gdelt | LIVE | 15min | Global event monitoring |
| opensky | LIVE | 60s | Real aircraft ADS-B |
| ais | DUAL | 30s | Real AISStream.io WebSocket OR demo fallback |
| coingecko | LIVE | 2min | BTC/ETH/XMR/ZEC |
| reddit | LIVE | 10min | 5 OSINT subreddits |
| faa_flights | LIVE | 45s | US domestic flights |
| ofac | LIVE | 24h | Treasury.gov SDN sanctions list |
| newsapi | DISABLED | 30min | Needs NEWSAPI_KEY |
| twitter | DISABLED | 5min | Needs TWITTER_BEARER_TOKEN |
| telegram | DISABLED | 5min | Needs TELEGRAM_API_ID + API_HASH |
| sentinel | DISABLED | 6h | Needs COPERNICUS credentials |

## External Integrations (10 total)
| Tool | Client | Status | Notes |
|------|--------|--------|-------|
| MISP | misp_client.py | Optional | Threat intelligence sharing |
| OpenCTI | opencti_client.py | Optional | Cyber threat intel (GraphQL) |
| Shodan | shodan_client.py | Optional | Internet device search |
| TheHive | thehive_client.py | Optional | Incident response |
| SpiderFoot | spiderfoot_client.py | Optional | OSINT automation |
| Maltego CE | maltego_client.py | Always on | Local transform server (XML) |
| Sigma Rules | sigma_engine.py | Always on | YAML rule detection engine |
| YARA | yara_engine.py | Always on | Pattern matching (native + fallback) |
| GeoServer | geoserver_client.py | Optional | WMS/WFS tile server |
| Metabase | metabase_client.py | Optional | SQL analytics dashboard |

## Production Features (Tier 3)
- JWT Auth: HMAC-SHA256, file-based users, admin/analyst roles, 7-day expiry
- Rate Limiting: 120 req/min per IP, HTTP 429
- Audit Logging: JSONL at data/audit.jsonl
- Webhooks: Slack, Discord, SMTP email (critical/high only for email)
- Backup: SQLite backup every 6h, 10-backup rotation, restore with safety backup

## Advanced Capabilities (Tier 4)
- Telegram: Telethon channel monitoring with demo fallback
- Sentinel-2: Copernicus CDSE catalog search, ROI monitoring
- RTL-SDR: WebSocket spectrum streaming (WS /ws/sdr), 1024-point FFT, demo mode
- Translation: Claude-powered detect/translate + sentiment analysis

## Key Design Decisions
- Leaflet CSS loaded via CDN `<link>` tag (not import) to avoid Next.js SSR error
- Globe uses `react-globe.gl` with dynamic import (ssr: false)
- Feeds run immediately on startup via `asyncio.create_task(_initial_fetch())`
- AI entity extraction runs on severity >= 3 signals, max 3 per feed cycle
- AIS field names: name, speed_kts, course_deg, heading_deg, flag_country
- OpenSky ADS-B emits to module "flights" (not "sigint") — all flight data consolidated
- FlightMap uses L.divIcon with inline SVG rotated by CSS transform for plane icons
- React 19 strict typing: use ternary `? : null` not `&&` when raw_data fields are `unknown`
- SQLite default, PostgreSQL via `DATABASE_URL=postgresql+asyncpg://...`
- All integrations use `.available` property for graceful degradation
- Auth disabled by default — enable with AUTH_ENABLED=true
- OFAC uses SHA-256 change detection to avoid reprocessing unchanged SDN list

## API Quick Reference
- Dashboard: GET /api/dashboard
- Signals: GET /api/signals?module=X&has_location=true
- Entities: GET /api/entities?search=X
- Alerts: GET /api/alerts
- Feeds: GET /api/feeds/status
- Health: GET /api/health
- Reports: POST /api/reports/generate (AI brief), POST /api/reports/generate-full (full intel report), POST /api/reports/generate-bluf (BLUF), POST /api/reports/ach (ACH), POST /api/reports/key-assumptions-check (KAC)
- WMD: GET /api/modules/wmd/facilities, GET /api/modules/wmd/indicators
- Counterintel: GET /api/modules/counterintel/personnel, GET /api/modules/counterintel/access-logs
- Auth: POST /api/auth/login, GET /api/auth/me
- Admin: GET /api/admin/audit, POST /api/admin/backups
- Integrations: GET /api/integrations/status
- SDR: WS /ws/sdr, POST /api/sdr/start, POST /api/sdr/stop
- Translate: POST /api/translate, POST /api/analyze-sentiment
- WebSocket: ws://localhost:8000/ws/dashboard, /ws/signals, /ws/alerts

## Startup
```bash
# Backend
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend && npm run dev

# Or double-click start.bat
```
