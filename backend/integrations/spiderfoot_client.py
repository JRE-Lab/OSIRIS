"""SpiderFoot OSINT automation integration."""
from __future__ import annotations
import logging
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

class SpiderFootClient:
    """Client for SpiderFoot HX REST API."""

    def __init__(self):
        self.base_url = settings.spiderfoot_url.rstrip("/") if settings.spiderfoot_url else ""
        self.api_key = settings.spiderfoot_api_key

    @property
    def available(self) -> bool:
        return bool(self.base_url)

    def _params(self) -> dict:
        return {"api_key": self.api_key} if self.api_key else {}

    async def start_scan(self, target: str, modules: list[str] | None = None, scan_name: str = "") -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=60.0) as client:
            params = {**self._params(), "scanname": scan_name or f"OSIRIS scan: {target}", "scantarget": target}
            if modules:
                params["usemodules"] = ",".join(modules)
            resp = await client.get(f"{self.base_url}/api/scan/start", params=params)
            resp.raise_for_status()
            return resp.json()

    async def get_scan_status(self, scan_id: str) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{self.base_url}/api/scan/{scan_id}/status", params=self._params())
            resp.raise_for_status()
            return resp.json()

    async def get_scan_results(self, scan_id: str, event_type: str = "") -> list[dict]:
        if not self.available:
            return []
        async with httpx.AsyncClient(timeout=30.0) as client:
            params = {**self._params(), "id": scan_id}
            if event_type:
                params["eventType"] = event_type
            resp = await client.get(f"{self.base_url}/api/scan/{scan_id}/data", params=params)
            resp.raise_for_status()
            return resp.json()

    async def list_scans(self) -> list[dict]:
        if not self.available:
            return []
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{self.base_url}/api/scan/list", params=self._params())
            resp.raise_for_status()
            return resp.json()

spiderfoot_client = SpiderFootClient()
