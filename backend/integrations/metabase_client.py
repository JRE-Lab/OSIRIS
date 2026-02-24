"""Metabase analytics dashboard connector for OSIRIS.

Connects to a Metabase instance for:
- Embedding analytics dashboards in the OSIRIS frontend
- Running saved questions/cards against OSIRIS data
- Managing database connections
- Sharing intelligence analytics views
"""
from __future__ import annotations
import logging
import httpx

from backend.core.config import settings

logger = logging.getLogger(__name__)


class MetabaseClient:
    """Client for Metabase REST API."""

    def __init__(self):
        self.base_url = getattr(settings, "metabase_url", "")
        self.username = getattr(settings, "metabase_username", "")
        self.password = getattr(settings, "metabase_password", "")
        self._session_token: str = ""

    @property
    def available(self) -> bool:
        return bool(self.base_url)

    def _url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}/api{path}"

    async def _ensure_session(self):
        """Get or refresh Metabase session token."""
        if self._session_token:
            return
        if not self.username or not self.password:
            return
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                self._url("/session"),
                json={"username": self.username, "password": self.password},
            )
            if resp.status_code == 200:
                self._session_token = resp.json().get("id", "")
                logger.info("Metabase session established")

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self._session_token:
            h["X-Metabase-Session"] = self._session_token
        return h

    async def health_check(self) -> dict:
        """Check Metabase connectivity and version."""
        if not self.available:
            return {"status": "not_configured"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(self._url("/health"))
                if resp.status_code == 200:
                    return {"status": "connected", "health": resp.json()}
                return {"status": "error", "code": resp.status_code}
        except Exception as e:
            return {"status": "unreachable", "error": str(e)}

    async def list_dashboards(self) -> list[dict]:
        """List all dashboards."""
        if not self.available:
            return []
        await self._ensure_session()
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(self._url("/dashboard"), headers=self._headers())
            if resp.status_code != 200:
                return []
            dashboards = resp.json()
            return [
                {
                    "id": d.get("id"),
                    "name": d.get("name", ""),
                    "description": d.get("description", ""),
                    "collection_id": d.get("collection_id"),
                    "created_at": d.get("created_at", ""),
                }
                for d in dashboards
            ]

    async def get_dashboard(self, dashboard_id: int) -> dict:
        """Get dashboard details including cards."""
        if not self.available:
            return {"error": "Metabase not configured"}
        await self._ensure_session()
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(self._url(f"/dashboard/{dashboard_id}"), headers=self._headers())
            if resp.status_code != 200:
                return {"error": f"Dashboard not found: {resp.status_code}"}
            return resp.json()

    async def list_cards(self) -> list[dict]:
        """List saved questions/cards."""
        if not self.available:
            return []
        await self._ensure_session()
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(self._url("/card"), headers=self._headers())
            if resp.status_code != 200:
                return []
            cards = resp.json()
            return [
                {
                    "id": c.get("id"),
                    "name": c.get("name", ""),
                    "description": c.get("description", ""),
                    "display": c.get("display", ""),
                    "collection_id": c.get("collection_id"),
                }
                for c in cards
            ]

    async def run_card(self, card_id: int, parameters: dict | None = None) -> dict:
        """Execute a saved question/card and return results."""
        if not self.available:
            return {"error": "Metabase not configured"}
        await self._ensure_session()
        url = self._url(f"/card/{card_id}/query")
        body = {}
        if parameters:
            body["parameters"] = [{"type": k, "value": v} for k, v in parameters.items()]
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(url, json=body, headers=self._headers())
            if resp.status_code != 200 and resp.status_code != 202:
                return {"error": f"Query failed: {resp.status_code}"}
            return resp.json()

    async def list_databases(self) -> list[dict]:
        """List configured databases in Metabase."""
        if not self.available:
            return []
        await self._ensure_session()
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(self._url("/database"), headers=self._headers())
            if resp.status_code != 200:
                return []
            data = resp.json()
            dbs = data.get("data", data) if isinstance(data, dict) else data
            if not isinstance(dbs, list):
                dbs = [dbs]
            return [
                {
                    "id": d.get("id"),
                    "name": d.get("name", ""),
                    "engine": d.get("engine", ""),
                    "is_full_sync": d.get("is_full_sync", False),
                }
                for d in dbs
            ]

    async def add_osiris_database(self, db_path: str = "data/osiris.db") -> dict:
        """Add the OSIRIS SQLite database to Metabase."""
        if not self.available:
            return {"error": "Metabase not configured"}
        await self._ensure_session()
        body = {
            "name": "OSIRIS Intelligence",
            "engine": "sqlite",
            "details": {"db": db_path},
            "is_full_sync": True,
            "auto_run_queries": True,
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self._url("/database"), json=body, headers=self._headers())
            if resp.status_code in (200, 201):
                return {"status": "added", "database": resp.json()}
            return {"status": "error", "code": resp.status_code}

    def get_embed_url(self, dashboard_id: int) -> str:
        """Get URL for embedding a Metabase dashboard in an iframe."""
        return f"{self.base_url.rstrip('/')}/public/dashboard/{dashboard_id}"

    def get_connection_guide(self) -> dict:
        """Return setup guide for connecting Metabase to OSIRIS."""
        return {
            "steps": [
                "1. Install Metabase: docker run -d -p 3001:3000 metabase/metabase",
                "2. Open http://localhost:3001 and complete setup wizard",
                "3. Add database: Settings > Admin > Databases > Add Database",
                "4. Select SQLite, set path to OSIRIS data/osiris.db",
                "5. Set METABASE_URL=http://localhost:3001 in .env",
                "6. Set METABASE_USERNAME and METABASE_PASSWORD in .env",
            ],
            "suggested_dashboards": [
                {"name": "Signal Overview", "tables": ["signals"], "charts": ["signals by module (pie)", "severity distribution (bar)", "signals over time (line)"]},
                {"name": "Entity Network", "tables": ["entities", "relationships"], "charts": ["entity types (donut)", "entities by module (bar)", "new entities over time"]},
                {"name": "Alert Triage", "tables": ["alerts"], "charts": ["alerts by tier (bar)", "alert status (pie)", "risk score distribution"]},
                {"name": "Feed Health", "description": "Monitor data ingestion health and signal counts per feed"},
            ],
            "key_tables": [
                "signals — Intelligence signals from all modules",
                "entities — Cross-module entities (people, orgs, locations, wallets, etc.)",
                "relationships — Entity-to-entity links with confidence scores",
                "alerts — Scored, actionable intelligence alerts",
                "reports — Generated intelligence products",
                "finint_transactions — Financial transaction records",
                "crypto_addresses — Tracked cryptocurrency addresses",
                "sigint_intercepts — Radio intercept log entries",
                "disinfo_narratives — Tracked disinformation narratives",
                "supply_chain_suppliers — Supplier risk profiles",
            ],
        }


metabase_client = MetabaseClient()
