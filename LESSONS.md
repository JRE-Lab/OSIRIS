# OSIRIS — Lessons Learned

## Technical Lessons

### Leaflet + Next.js
- **NEVER** use `import "leaflet/dist/leaflet.css"` in dynamically imported components
- Leaflet CSS must be injected via CDN `<link>` tag before map initialization
- All Leaflet/Globe components MUST use `dynamic(() => import(...), { ssr: false })`
- The `_leaflet_pos` undefined error means CSS wasn't loaded before L.map()

### React 19 + TypeScript
- `useRef<T>()` requires an initial value in React 19: use `useRef<T>(undefined)`
- `Record<string, unknown>` values need `String()` wrapper to be valid ReactNode
- Dynamic imports with SSR disabled are the pattern for any browser-only library

### FastAPI + SQLAlchemy Async
- `async_sessionmaker` not `sessionmaker` for async sessions
- `expire_on_commit=False` is required to access attributes after commit
- APScheduler `interval` jobs don't run immediately — need explicit first trigger
- Use `asyncio.create_task()` in lifespan for startup data fetching

### Data Feed Architecture
- AIS field naming: different sources use different field names (name vs vessel_name, speed vs speed_kts)
- Always provide fallback field names: `raw.get("name", raw.get("vessel_name", "Unknown"))`
- Demo data is essential — never require API keys for basic functionality
- Reddit public JSON works without API key: `reddit.com/r/X/hot.json` with proper User-Agent
- OpenSky Network API is free and provides 4500+ real aircraft positions
- CoinGecko free tier has no key requirement

### Feed Manager
- FALLBACK_WEIGHTS pattern from BTC dashboard applies: always have fallback/demo data
- Run initial fetch 2s after startup to ensure DB is ready
- Max 3 AI extractions per feed cycle to control costs
- Signal deduplication by URL/ID is critical for RSS/news feeds

### AIS WebSocket (AISStream.io)
- Free API key from aisstream.io for real vessel data
- WebSocket at `wss://stream.aisstream.io/v0/stream` — send subscription JSON on connect
- Parse both `PositionReport` and `ShipStaticData` message types
- Buffer cap at 500 messages per cycle to prevent memory issues
- Auto-reconnect with 10s backoff on disconnect
- Demo fallback generates 50 vessels on 20 real shipping lanes

### OFAC/Sanctions Feed
- Treasury.gov SDN CSV is public, no API key needed
- SHA-256 hash of CSV content for change detection — only reprocess on changes
- First-run mode: emit summary signal + top 20 high-risk entries (not all 1000+)
- Map program names (e.g., "IRAN", "SDGT") to country locations

### JWT Authentication
- HMAC-SHA256 is sufficient for single-server deployments (no RS256 needed)
- File-based user store at `data/users.json` — no extra DB tables
- Default admin credentials should be documented clearly for first-time setup
- `AUTH_ENABLED=false` default prevents locking out users during development
- Password hashing: SHA-256 with secret_key salt (not bcrypt — simpler, adequate for this use case)

### Rate Limiting
- In-memory sliding window is fine for single-process deployment
- 120 req/min per IP is reasonable for dashboard with WebSocket (reduces REST polling)
- Return HTTP 429 with Retry-After header

### Webhook Alerting
- Slack and Discord both accept simple JSON POST with `text`/`content` field
- Email notifications should be throttled to critical/high tier only
- SMTP config needs host, port, TLS, username, password — use a single connection string

### RTL-SDR Spectrum Streaming
- WebSocket pub/sub pattern: each client gets its own asyncio.Queue
- Dead subscriber cleanup prevents memory leaks — check queue.full()
- Demo mode with synthetic FM (88-108 MHz) + ADS-B (1090 MHz) for testing without hardware
- 1024-point FFT at ~10fps real, ~5fps demo

### Sentinel-2 / Copernicus
- CDSE replaced old SciHub — use `https://catalogue.dataspace.copernicus.eu/odata/v1/`
- OAuth2 token from `identity.dataspace.copernicus.eu`
- OData filter queries for date, cloud cover, bbox
- Cloud cover threshold 30% is good default for usable imagery

### External Integrations Pattern
- All integration clients use singleton pattern with `.available` property
- Graceful degradation: if URL or API key not configured, `.available = False`
- Never fail the main application if an integration is down
- TheHive severity mapping: OSIRIS tiers (critical/high/medium/low) -> TheHive (1-4)

### Translation / NLP
- ASCII-ratio heuristic (>90% ASCII = English) avoids API call for English text
- Claude is better at translation + sentiment than dedicated NLP libraries for this use case
- Budget controls are essential — translation can burn through API credits fast

### Maltego CE Transforms
- Maltego expects `MaltegoTransformResponseMessage` XML — use `xml.etree.ElementTree`
- Map OSIRIS entity types to Maltego types: person->maltego.Person, org->maltego.Company, etc.
- Local Transform Server endpoints just return XML — no Maltego SDK needed
- Edge labels go in `<EdgeProperties><Label>` not in entity properties

### Sigma Rules Engine
- Sigma YAML has `detection.condition` + named detection blocks (e.g., `selection`, `filter`)
- Conditions support: `and`, `or`, `not`, `1 of X*`, `all of X*`
- Pre-compile wildcard patterns (`*` -> `.*`) to regex for fast matching
- Flatten signal dicts to searchable strings for broad matching
- PyYAML is optional — Sigma rules can also be submitted as JSON dicts via API

### YARA Pattern Matching
- `yara-python` requires C build tools — use regex fallback when not available
- Compile all rules into a single `yara.Rules` object for efficient scanning
- Extract text from signal summary + raw_data fields for scanning
- Parse YARA source strings section for regex fallback (quoted strings + regex patterns)

### GeoServer / WMS / WFS
- GeoServer REST API at `/rest/` for management, OWS at `/{workspace}/ows` for OGC services
- WMS GetMap URL can be used directly as Leaflet `L.tileLayer.wms()` source
- Always create workspace before publishing layers
- Health check via `/rest/about/version.json`

### Metabase Analytics
- Session-based auth: POST /api/session with username/password, get session ID
- `X-Metabase-Session` header for all subsequent requests
- SQLite databases can be added via POST /api/database with `engine: "sqlite"`
- Embed URLs work for public dashboards — private dashboards need JWT embedding

## Architecture Lessons
- Event bus pub/sub enables loose coupling between modules
- Singleton pattern (ai_engine, event_bus, feed_manager) simplifies dependency management
- SQLite is fine for dev/single-user but would need PostgreSQL for multi-user
- WebSocket broadcast for real-time push is more efficient than polling
- Rate limiting + audit logging should be middleware (applied globally)
- Backup scheduler runs in APScheduler alongside feed schedulers
- Integration clients should be separate from core modules (backend/integrations/ not backend/core/)

## Cost Control
- AI budget tracking is essential — $5/day default prevents runaway costs
- Only extract entities from severity >= 3 signals
- CoinGecko, OpenSky, GDELT, Reddit, OFAC SDN are all free
- Paid APIs (NewsAPI, Twitter, AISHub) are optional with graceful degradation
- Telegram monitoring is free with personal API credentials
- Sentinel-2 imagery is free from Copernicus (just needs registration)
- Shodan free tier: limited searches but host lookups work
