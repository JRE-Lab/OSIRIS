"""MISP Threat Intelligence Sharing Platform integration."""
from __future__ import annotations
import logging
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

class MISPClient:
    """Client for MISP (Malware Information Sharing Platform) API."""

    def __init__(self):
        self.base_url = settings.misp_url.rstrip("/") if settings.misp_url else ""
        self.api_key = settings.misp_api_key

    @property
    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _headers(self) -> dict:
        return {"Authorization": self.api_key, "Accept": "application/json", "Content-Type": "application/json"}

    async def search_events(self, keyword: str = "", limit: int = 25) -> list[dict]:
        if not self.available:
            return []
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            body = {"returnFormat": "json", "limit": limit, "page": 1}
            if keyword:
                body["value"] = keyword
            resp = await client.post(f"{self.base_url}/events/restSearch", json=body, headers=self._headers())
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", [])

    async def search_attributes(self, value: str, type_attribute: str = "") -> list[dict]:
        if not self.available:
            return []
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            body = {"returnFormat": "json", "value": value}
            if type_attribute:
                body["type"] = type_attribute
            resp = await client.post(f"{self.base_url}/attributes/restSearch", json=body, headers=self._headers())
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", {}).get("Attribute", [])

    async def get_event(self, event_id: int) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            resp = await client.get(f"{self.base_url}/events/view/{event_id}", headers=self._headers())
            resp.raise_for_status()
            return resp.json().get("Event", {})

    async def create_event(self, info: str, threat_level: int = 2, analysis: int = 0, distribution: int = 0) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            body = {"Event": {"info": info, "threat_level_id": threat_level, "analysis": analysis, "distribution": distribution}}
            resp = await client.post(f"{self.base_url}/events/add", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json().get("Event", {})

    async def add_attribute(self, event_id: int, type_attr: str, value: str, category: str = "Network activity") -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            body = {"Attribute": {"type": type_attr, "value": value, "category": category}}
            resp = await client.post(f"{self.base_url}/attributes/add/{event_id}", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def export_osiris_alert(self, alert: dict) -> dict:
        """Export an OSIRIS alert as a MISP event."""
        event = await self.create_event(
            info=f"OSIRIS Alert: {alert.get('description', 'Unknown')}",
            threat_level=min(4, max(1, 5 - int(alert.get('risk_score', 50) / 25))),
        )
        return event

misp_client = MISPClient()
