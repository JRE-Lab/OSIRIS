"""OpenCTI Cyber Threat Intelligence integration."""
from __future__ import annotations
import logging
import httpx
from backend.core.config import settings

logger = logging.getLogger(__name__)

class OpenCTIClient:
    """Client for OpenCTI GraphQL API."""

    def __init__(self):
        self.base_url = settings.opencti_url.rstrip("/") if settings.opencti_url else ""
        self.api_key = settings.opencti_api_key

    @property
    def available(self) -> bool:
        return bool(self.base_url and self.api_key)

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    async def query(self, graphql_query: str, variables: dict | None = None) -> dict:
        if not self.available:
            return {}
        async with httpx.AsyncClient(timeout=30.0) as client:
            body = {"query": graphql_query}
            if variables:
                body["variables"] = variables
            resp = await client.post(f"{self.base_url}/graphql", json=body, headers=self._headers())
            resp.raise_for_status()
            return resp.json().get("data", {})

    async def search_indicators(self, keyword: str, limit: int = 25) -> list[dict]:
        query = """
        query SearchIndicators($search: String, $first: Int) {
            indicators(search: $search, first: $first) {
                edges { node { id name pattern pattern_type valid_from valid_until x_opencti_score } }
            }
        }"""
        data = await self.query(query, {"search": keyword, "first": limit})
        return [e["node"] for e in data.get("indicators", {}).get("edges", [])]

    async def search_threat_actors(self, keyword: str = "", limit: int = 25) -> list[dict]:
        query = """
        query SearchActors($search: String, $first: Int) {
            threatActors(search: $search, first: $first) {
                edges { node { id name description sophistication resource_level primary_motivation } }
            }
        }"""
        data = await self.query(query, {"search": keyword, "first": limit})
        return [e["node"] for e in data.get("threatActors", {}).get("edges", [])]

    async def get_stix_bundle(self, entity_id: str) -> dict:
        query = """
        query GetBundle($id: String!) {
            stixObjectOrStixRelationship(id: $id) { ... on StixDomainObject { toStix } }
        }"""
        return await self.query(query, {"id": entity_id})

opencti_client = OpenCTIClient()
