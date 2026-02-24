"""Shodan Internet-connected device search integration."""
from __future__ import annotations
import logging
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

class ShodanClient:
    """Client for Shodan REST API."""

    def __init__(self):
        self.api_key = settings.shodan_api_key

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    async def search(self, query: str, page: int = 1) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://api.shodan.io/shodan/host/search", params={"key": self.api_key, "query": query, "page": page})
            resp.raise_for_status()
            return resp.json()

    async def host_info(self, ip: str) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"https://api.shodan.io/shodan/host/{ip}", params={"key": self.api_key})
            resp.raise_for_status()
            return resp.json()

    async def dns_resolve(self, hostnames: list[str]) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://api.shodan.io/dns/resolve", params={"key": self.api_key, "hostnames": ",".join(hostnames)})
            resp.raise_for_status()
            return resp.json()

    async def exploits_search(self, query: str) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://exploits.shodan.io/api/search", params={"key": self.api_key, "query": query})
            resp.raise_for_status()
            return resp.json()

shodan_client = ShodanClient()
