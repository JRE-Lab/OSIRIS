# OSIRIS

A dashboard that pulls public feeds (news, aircraft, sanctions, crypto prices) into one searchable database and shows them on maps and topic pages.

![Flight page showing live aircraft from the OpenSky Network](docs/images/flights.png)

*Real screenshot, taken in December 2026 with live OpenSky data.*

## Why it matters

Open-source intelligence work often starts with the same chore: checking many public sources that all use different formats. OSIRIS turns each source into one common record (time, place, severity, summary, original data) so they can be searched, mapped and compared together.

It also shows where data came from. A feed that has no key or cannot be reached falls back to made-up records, and those are marked `[SAMPLE]` everywhere they appear.

## What works today

| Source | State when last run |
|---|---|
| World news (BBC and New York Times RSS) | Live |
| Aircraft positions (OpenSky Network) | Live, sample flights if it cannot be reached |
| US Treasury sanctions list (OFAC) | Live |
| Crypto prices (CoinGecko) | Live |
| World news events (GDELT) | Limits how often it can be called. Returned "too many requests" when tested |
| Reddit | Blocked. Reddit refuses requests without an API key |
| Ships (AISStream) and satellite images (Copernicus) | Sample data until you add a free key |
| NewsAPI, X, Telegram | Need a key. Not tested |

**Insider threat demo.** Seven rules check a made-up access log for things like repeated failed logins, files opened above a person's clearance, and copying soon after a USB drive is plugged in. The alerts and risk scores on the page come from running those rules.

![Insider threat page with sample users, risk scores and flagged events](docs/images/insider-threat.png)

*Real screenshot. The people and events are fictional.*

## Known limits

- The other analysis code in `backend/modules` (crisis scoring, financial patterns, ship tracking and more) is written but not yet connected to the dashboard. Several pages therefore only list incoming records.
- AI reports use the Claude API and need your own key. They were not tested in this release.
- Clients for ten outside tools, such as MISP, OpenCTI and Shodan, are included but have not been tested against real servers.
- Sigma support covers simple text matches, not the whole rule format.
- The dashboard has no sign-in page. With sign-in turned on, only the API works.
- This is a personal project for one computer. It has not been hardened for the internet.

## How it works

```
public feeds -> common record -> SQLite database -> FastAPI -> Next.js dashboard
                                                       \-> live updates by WebSocket
```

- `backend/feeds`: one small class per source, with a shared run, error and status cycle
- `backend/api`: the web API
- `backend/modules/counterintel`: the seven insider threat rules
- `frontend`: the dashboard

## Setup

You need Python 3.11 or newer and Node.js 20.9 or newer. No keys are required.

```bash
git clone https://github.com/JRE-Lab/OSIRIS.git
cd OSIRIS
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Mac or Linux
pip install -e ".[dev]"
python -m backend.seed_data     # optional sample data
python -m backend.main
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3004. The first load of every feed takes a minute or two. On Windows, `start.bat` does the same steps in one go.

To add keys, copy `.env.example` to `.env` and fill in the ones you want.

## Security

- The server listens only on your own computer by default.
- Sign-in is off by default. To turn it on, set `AUTH_ENABLED=true`, a `SECRET_KEY` of at least 32 characters and an `ADMIN_PASSWORD` of at least 12. The server will not start without them. There is no default password.
- Passwords are stored as salted scrypt hashes.

## Tests

```bash
python -m pytest
```

The tests cover sign-in, protected routes, feed errors and sample labels, the insider threat rules and Sigma matching. They use no network. GitHub Actions runs them and builds the dashboard on every push to `main`.

## How it was built

I designed, directed and tested this project, and built it with AI coding tools.

## License

No license has been chosen yet, so all rights are reserved. You are welcome to read the code.
