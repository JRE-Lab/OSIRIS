"""TheHive incident response case management integration."""
from __future__ import annotations
import logging
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

class TheHiveClient:
    """Client for TheHive4 REST API."""

    def __init__(self):
        self.base_url = settings.thehive_url.rstrip("/") if settings.thehive_url else ""
        self.api_key = settings.thehive_api_key

    @property
    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    async def create_case(self, title: str, description: str, severity: int = 2, tlp: int = 2, tags: list[str] | None = None) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            body = {"title": title, "description": description, "severity": severity, "tlp": tlp, "tags": tags or []}
            resp = await client.post(f"{self.base_url}/api/case", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def create_alert(self, title: str, description: str, type_: str = "osiris", source: str = "OSIRIS", severity: int = 2, artifacts: list[dict] | None = None) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            body = {"title": title, "description": description, "type": type_, "source": source, "severity": severity, "artifacts": artifacts or []}
            resp = await client.post(f"{self.base_url}/api/alert", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def list_cases(self, limit: int = 25) -> list[dict]:
        if not self.available:
            return []
        async with httpx.AsyncClient(timeout=30.0) as client:
            body = {"query": {"_name": "listCase"}, "range": f"0-{limit}"}
            resp = await client.post(f"{self.base_url}/api/v1/query", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    async def export_osiris_alert(self, alert: dict) -> dict:
        """Export an OSIRIS alert to TheHive as an alert."""
        severity_map = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        sev = severity_map.get(alert.get("risk_tier", "medium"), 2)
        return await self.create_alert(
            title=f"OSIRIS: {alert.get('description', 'Alert')}",
            description=f"Module: {alert.get('module', 'unknown')}\nRisk Score: {alert.get('risk_score', 0)}\nType: {alert.get('alert_type', 'unknown')}",
            severity=sev,
            artifacts=[{"dataType": "other", "data": str(alert)}],
        )

thehive_client = TheHiveClient()
