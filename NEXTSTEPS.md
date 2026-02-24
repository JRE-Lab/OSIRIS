# OSIRIS (Operational Signal Integration, Reporting & Intelligence Synthesis) — Next Steps & Recommendations

> Current state: **v1.4.0** — 98+ backend routes, 22 frontend pages, 14 modules, 12+ feeds, 10 integrations, 3 SAT methods, WMD/CBRNE tracking, counterintel insider threat detection

---

## 1. Launch & Validate (Priority: High)

- [ ] Start the full stack (`start.bat` or manual) and walk through every page
- [ ] Verify the `/integrations` page loads and shows correct status for all 10 tools
- [ ] Confirm feeds are populating signals, entities, and alerts
- [ ] Test the AI report generator (needs `ANTHROPIC_API_KEY`)
- [ ] Run `python -m backend.seed_data` to populate WMD facilities and counterintel access logs
- [ ] Verify `/wmd` page shows 8 facilities with risk scores and I&W indicators
- [ ] Verify `/counterintel` page shows personnel risk table and flagged access logs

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

## 4. WMD/CBRNE Module Enhancements (Priority: Medium)

The WMD module is functional with seed data and live GDELT/RSS tagging. Next steps:

- [ ] **IAEA RSS feed** — Add dedicated RSS source for IAEA press releases and safeguards updates
- [ ] **SIPRI / Arms Control data** — Integrate Stockholm International Peace Research Institute open data
- [ ] **Sanctions cross-reference** — Link WMD facilities/countries with OFAC SDN entities in FININT module
- [ ] **Satellite imagery integration** — Connect Sentinel-2 change detection to monitor known WMD facility locations
- [ ] **Proliferation network mapping** — Use Actor Networks module to map procurement networks linked to WMD programs
- [ ] **Treaty compliance tracking** — Add JCPOA, NPT, CWC, BWC compliance status fields to facilities
- [ ] **Export control alerts** — Monitor dual-use technology exports using supply chain module data
- [ ] **Historical timeline** — Track facility status changes over time with versioned snapshots

## 5. Counterintelligence Enhancements (Priority: Medium)

The CI module has 7 detection rules and seed data. Next steps:

- [ ] **SIEM log ingestion** — Accept Syslog/CEF/LEEF formatted logs from real security infrastructure
- [ ] **Active Directory integration** — Pull real user accounts, group memberships, clearance levels
- [ ] **UEBA (User Entity Behavior Analytics)** — Baseline normal behavior per user, flag statistical outliers
- [ ] **Automated risk score updates** — Recalculate user risk scores on each new flagged event
- [ ] **Case management** — Link flagged events to investigation cases (integrate with TheHive)
- [ ] **Polygraph/CI interview scheduling** — Track investigative actions per high-risk user
- [ ] **Foreign contact reporting** — Import and correlate foreign contact reports with access patterns
- [ ] **DLP integration** — Correlate Data Loss Prevention alerts with access logs

## 6. Structured Analytic Techniques Enhancements (Priority: Medium)

ACH, KAC, and BLUF are functional. Next steps:

- [ ] **Red Team / Blue Team analysis** — AI-powered adversary simulation technique
- [ ] **Devil's Advocacy** — Systematic challenge of key assessments with counter-evidence
- [ ] **Scenario Generation** — Structured what-if scenarios with probability assignments
- [ ] **Indicators & Warnings (I&W) Watchlists** — Create persistable indicator watchlists from ACH/KAC outputs
- [ ] **SAT history** — Track and compare previous ACH matrices and assumption checks over time
- [ ] **Team collaboration** — Multi-analyst ACH with merged consistency ratings
- [ ] **Export to ICD 203 format** — Standard IC analytic product format for dissemination

## 7. Polish the Frontend (Priority: Medium)

- [ ] **Entity detail page** (`/entities/[id]`) — currently just a list view, no relationship graph visualization
- [ ] **Dark mode toggle** — everything is dark already but no user preference toggle
- [ ] **Mobile responsiveness** — sidebar doesn't collapse on small screens
- [ ] **Loading states** — most pages show nothing while API calls are in-flight
- [ ] **Error boundaries** — a failed API call can crash a page silently
- [ ] **WMD map view** — Plot facility locations on Leaflet map with threat-level color coding
- [ ] **Counterintel timeline** — Visual timeline of flagged events per user for investigation review

## 8. Data Enrichment (Priority: Medium)

- [x] **Social feeds live** — Reddit and Twitter/X feeds connected with live engagement dashboard
- [x] **Financial feeds live** — OFAC SDN sanctions monitoring with program breakdown and entity analysis
- [x] **Crypto feeds live** — CoinGecko price tickers with 24h change, volume, market cap display
- [x] **Supply chain feeds live** — Geographic exposure, sanctions programs, risk model visualization
- [x] **Flight tracking enhanced** — Interactive map with plane icons, projected paths, altitude coloring
- [x] **WMD cross-module tagging** — GDELT and RSS feeds auto-tag proliferation-related articles
- [ ] **Enable Telegram feed** — free API from my.telegram.org, monitors public OSINT channels
- [ ] **Enable Sentinel-2 feed** — free Copernicus account for satellite imagery change detection
- [ ] **Add more RSS feeds** — currently only BBC/NYT; add Reuters, AP, Al Jazeera, IAEA, SIPRI
- [ ] **OFAC SDN cross-reference** — link FININT entities with supply chain and WMD sanctions data

## 9. Cross-Module Correlation (Priority: Medium-High)

The most powerful feature of a unified platform is cross-domain intelligence correlation:

- [ ] **WMD ↔ FININT** — Link shell company financial flows to WMD procurement indicators
- [ ] **WMD ↔ Supply Chain** — Cross-reference dual-use technology exports with known facility requirements
- [ ] **Counterintel ↔ WMD** — Flag personnel accessing WMD-related classified materials
- [ ] **Counterintel ↔ Crypto** — Correlate insider threats with cryptocurrency transactions
- [ ] **SIGINT ↔ WMD** — Link intercepted communications to known proliferation networks
- [ ] **Maritime ↔ Supply Chain** — Track vessels carrying dual-use cargo to sanctioned ports
- [ ] **Geospatial ↔ WMD** — Automated change detection on known facility coordinates
- [ ] **Actor Networks ↔ All** — Entity graph that spans every module for 360-degree intelligence picture

## 10. Deployment (Priority: Low until validated locally)

- [ ] **Docker Compose** — containerize backend + frontend + SQLite volume
- [ ] **PostgreSQL migration** — set `DATABASE_URL=postgresql+asyncpg://...` for production-grade persistence
- [ ] **HTTPS / reverse proxy** — Nginx or Caddy in front for TLS
- [ ] **VPS deployment** — DigitalOcean droplet or similar

## 11. Testing (Priority: Low but smart to start)

- [ ] No tests exist yet — add `pytest` for backend routes and feed parsers
- [ ] Frontend: basic Playwright or Cypress smoke tests for page loads
- [ ] Integration tests: mock external API responses for Shodan/MISP/OpenCTI

---

## Remaining Lab Repos (Available for Integration)

The following 13 labs remain in the `OSIRIS v1.0.0` folder and could be integrated as future modules:

| Lab | Module Potential | Priority |
|-----|-----------------|----------|
| cloud-security-misconfiguration-lab | Cloud security posture module | Medium |
| cowrie-honeypot-canary-lab | Deception/honeypot module | Medium |
| digital-forensics-incident-response-lab | DFIR case management module | High |
| fisma-nist-compliance-assessment-lab | Compliance tracking module | Medium |
| kali-nmap-scans-lab | Network reconnaissance module | Low |
| malware-analysis-sandbox-lab | Malware analysis module | High |
| nessus-vulnerability-scanning-lab | Vulnerability management module | Medium |
| phishing-email-analysis-lab | Phishing detection module | Medium |
| sentinel-log-ingestion-lab | SIEM log ingestion module | High |
| suricata-network-traffic-lab | Network IDS module | Medium |
| threat-detection-response-lab | Threat hunting module | High |
| zero-trust-network-segmentation-lab | Zero trust architecture module | Low |

**Top 4 recommended for next integration:**
1. **digital-forensics-incident-response-lab** — DFIR is a natural companion to counterintelligence
2. **malware-analysis-sandbox-lab** — Pairs with YARA integration already built
3. **sentinel-log-ingestion-lab** — Would feed real data to counterintel + crisis modules
4. **threat-detection-response-lab** — Complements Sigma rules + alert correlation engine

---

## Suggested First Actions

1. `start.bat` → open browser → walk through every page including `/wmd` and `/counterintel`
2. Run `python -m backend.seed_data` to populate WMD/CI demo data
3. Drop a few Sigma YAML rules into `data/sigma_rules/` and test scanning
4. Spin up Metabase via Docker and connect it to `osiris.db`
5. Add 2-3 more RSS feeds for broader crisis + proliferation coverage
6. Try an ACH analysis: POST to `/api/reports/ach` with 2-3 hypotheses

The platform is functionally complete with 14 intelligence modules. The main gap is **real data flowing through real integrations** — the code is there, it just needs API keys and services pointed at it.
