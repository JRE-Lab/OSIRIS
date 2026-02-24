# OSIRIS — Next Steps & Recommendations

> Current state: **v1.3.0** — 91 backend routes, 20 frontend pages, 12 modules, 12+ feeds, 10 integrations, interactive flight map, live module dashboards

---

## 1. Launch & Validate (Priority: High)

- [ ] Start the full stack (`start.bat` or manual) and walk through every page
- [ ] Verify the `/integrations` page loads and shows correct status for all 10 tools
- [ ] Confirm feeds are populating signals, entities, and alerts
- [ ] Test the AI report generator (needs `ANTHROPIC_API_KEY`)

## 2. Connect Real Integrations (Priority: High)

All 10 integrations are built but only Maltego/Sigma/YARA work without external services. To light up the others:

| Integration | How to Set Up |
|-------------|---------------|
| **Shodan** | Sign up at [shodan.io](https://shodan.io) (free tier gives basic lookups). Set `SHODAN_API_KEY` in `.env` |
| **MISP** | Self-hosted via Docker: `docker run -p 443:443 harvarditsecurity/misp`. Set `MISP_URL` + `MISP_API_KEY` |
| **TheHive** | Docker: `docker run -p 9000:9000 strangebee/thehive`. Set `THEHIVE_URL` + `THEHIVE_API_KEY` |
| **OpenCTI** | Docker Compose from [opencti.io](https://docs.opencti.io/latest/deployment/installation/). Set `OPENCTI_URL` + `OPENCTI_API_KEY` |
| **SpiderFoot** | Docker: `docker run -p 5001:5001 spiderfoot/spiderfoot`. Set `SPIDERFOOT_URL` + `SPIDERFOOT_API_KEY` |
| **Metabase** | `docker run -p 3000:3000 metabase/metabase` — point it at `data/osiris.db` |
| **GeoServer** | `docker run -p 8080:8080 kartoza/geoserver` — instant WMS/WFS tile server |

## 3. Add Sigma & YARA Rule Packs (Priority: Medium)

The engines are built but the rule directories are empty:

- **Sigma**: Drop `.yml` files into `data/sigma_rules/` — grab community rules from [SigmaHQ/sigma](https://github.com/SigmaHQ/sigma)
- **YARA**: Drop `.yar` files into `data/yara_rules/` — grab from [Yara-Rules/rules](https://github.com/Yara-Rules/rules)
- Rules auto-load on startup and enable signal scanning from the `/integrations` page

## 4. Polish the Frontend (Priority: Medium)

- [ ] **Entity detail page** (`/entities/[id]`) — currently just a list view, no relationship graph visualization
- [ ] **Dark mode toggle** — everything is dark already but no user preference toggle
- [ ] **Mobile responsiveness** — sidebar doesn't collapse on small screens
- [ ] **Loading states** — most pages show nothing while API calls are in-flight
- [ ] **Error boundaries** — a failed API call can crash a page silently

## 5. Data Enrichment (Priority: Medium)

- [x] **Social feeds live** — Reddit and Twitter/X feeds connected with live engagement dashboard
- [x] **Financial feeds live** — OFAC SDN sanctions monitoring with program breakdown and entity analysis
- [x] **Crypto feeds live** — CoinGecko price tickers with 24h change, volume, market cap display
- [x] **Supply chain feeds live** — Geographic exposure, sanctions programs, risk model visualization
- [x] **Flight tracking enhanced** — Interactive map with plane icons, projected paths, altitude coloring
- [ ] **Enable Telegram feed** — free API from my.telegram.org, monitors public OSINT channels
- [ ] **Enable Sentinel-2 feed** — free Copernicus account for satellite imagery change detection
- [ ] **Add more RSS feeds** — currently only BBC/NYT; add Reuters, AP, Al Jazeera for broader coverage
- [ ] **OFAC SDN cross-reference** — link FININT entities with supply chain sanctions data

## 6. Deployment (Priority: Low until validated locally)

- [ ] **Docker Compose** — containerize backend + frontend + SQLite volume
- [ ] **PostgreSQL migration** — set `DATABASE_URL=postgresql+asyncpg://...` for production-grade persistence
- [ ] **HTTPS / reverse proxy** — Nginx or Caddy in front for TLS
- [ ] **VPS deployment** — DigitalOcean droplet or similar

## 7. Testing (Priority: Low but smart to start)

- [ ] No tests exist yet — add `pytest` for backend routes and feed parsers
- [ ] Frontend: basic Playwright or Cypress smoke tests for page loads
- [ ] Integration tests: mock external API responses for Shodan/MISP/OpenCTI

---

## Suggested First Actions

1. `start.bat` → open browser → walk through every page
2. Drop a few Sigma YAML rules into `data/sigma_rules/` and test scanning
3. Spin up Metabase via Docker and connect it to `osiris.db`
4. Add 2-3 more RSS feeds for broader crisis coverage

The platform is functionally complete. The main gap is **real data flowing through real integrations** — the code is there, it just needs API keys and services pointed at it.
