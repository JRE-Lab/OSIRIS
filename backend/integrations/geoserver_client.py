"""GeoServer WMS/WFS integration for OSIRIS geospatial module.

Connects to a GeoServer instance for:
- WMS tile serving (map overlays for Leaflet)
- WFS feature queries (vector data)
- Publishing OSIRIS geospatial data as layers
- Managing workspaces and datastores
"""
from __future__ import annotations
import logging
import httpx

from backend.core.config import settings

logger = logging.getLogger(__name__)


class GeoServerClient:
    """Client for GeoServer REST API + OGC services."""

    def __init__(self):
        self.base_url = getattr(settings, "geoserver_url", "")
        self.username = getattr(settings, "geoserver_username", "admin")
        self.password = getattr(settings, "geoserver_password", "geoserver")
        self.workspace = getattr(settings, "geoserver_workspace", "osiris")

    @property
    def available(self) -> bool:
        return bool(self.base_url)

    def _rest_url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}/rest{path}"

    def _ows_url(self, service: str = "wms") -> str:
        return f"{self.base_url.rstrip('/')}/{self.workspace}/ows"

    async def get_capabilities(self, service: str = "wms") -> dict:
        """Get WMS or WFS capabilities."""
        if not self.available:
            return {"error": "GeoServer not configured"}
        url = self._ows_url(service)
        params = {"service": service.upper(), "request": "GetCapabilities"}
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params=params)
            return {"status": resp.status_code, "content_type": resp.headers.get("content-type", ""), "url": str(resp.url)}

    async def list_layers(self) -> list[dict]:
        """List all layers in the OSIRIS workspace."""
        if not self.available:
            return []
        url = self._rest_url(f"/workspaces/{self.workspace}/layers.json")
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, auth=(self.username, self.password))
            if resp.status_code != 200:
                return []
            data = resp.json()
            layers_obj = data.get("layers", {})
            layer_list = layers_obj.get("layer", [])
            if isinstance(layer_list, dict):
                layer_list = [layer_list]
            return [{"name": l.get("name", ""), "href": l.get("href", "")} for l in layer_list]

    async def get_layer_info(self, layer_name: str) -> dict:
        """Get detailed info about a specific layer."""
        if not self.available:
            return {"error": "GeoServer not configured"}
        url = self._rest_url(f"/layers/{self.workspace}:{layer_name}.json")
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, auth=(self.username, self.password))
            if resp.status_code != 200:
                return {"error": f"Layer not found: {resp.status_code}"}
            return resp.json()

    async def create_workspace(self) -> dict:
        """Create the OSIRIS workspace if it doesn't exist."""
        if not self.available:
            return {"error": "GeoServer not configured"}
        url = self._rest_url("/workspaces.json")
        body = {"workspace": {"name": self.workspace}}
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json=body, auth=(self.username, self.password))
            if resp.status_code == 201:
                return {"status": "created", "workspace": self.workspace}
            elif resp.status_code == 409:
                return {"status": "exists", "workspace": self.workspace}
            return {"status": "error", "code": resp.status_code}

    async def get_wms_url(self, layer_name: str, bbox: dict | None = None, width: int = 768, height: int = 768, srs: str = "EPSG:4326", fmt: str = "image/png") -> str:
        """Generate a WMS GetMap URL for embedding in Leaflet."""
        base = self._ows_url("wms")
        params = {
            "service": "WMS",
            "version": "1.1.1",
            "request": "GetMap",
            "layers": f"{self.workspace}:{layer_name}",
            "srs": srs,
            "format": fmt,
            "width": str(width),
            "height": str(height),
            "transparent": "true",
        }
        if bbox:
            params["bbox"] = f"{bbox.get('west', -180)},{bbox.get('south', -90)},{bbox.get('east', 180)},{bbox.get('north', 90)}"
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{base}?{query}"

    async def get_wfs_features(self, layer_name: str, bbox: dict | None = None, max_features: int = 100, output_format: str = "application/json") -> dict:
        """Query vector features via WFS."""
        if not self.available:
            return {"error": "GeoServer not configured"}
        url = self._ows_url("wfs")
        params = {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeName": f"{self.workspace}:{layer_name}",
            "outputFormat": output_format,
            "maxFeatures": str(max_features),
        }
        if bbox:
            params["bbox"] = f"{bbox.get('south', -90)},{bbox.get('west', -180)},{bbox.get('north', 90)},{bbox.get('east', 180)}"
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(url, params=params)
            if "json" in output_format:
                return resp.json()
            return {"content": resp.text[:5000], "content_type": resp.headers.get("content-type", "")}

    async def publish_geojson(self, layer_name: str, geojson: dict) -> dict:
        """Publish GeoJSON data as a new layer via REST API."""
        if not self.available:
            return {"error": "GeoServer not configured"}
        # First ensure workspace exists
        await self.create_workspace()

        # Create datastore
        ds_url = self._rest_url(f"/workspaces/{self.workspace}/datastores.json")
        ds_body = {
            "dataStore": {
                "name": layer_name,
                "type": "GeoJSON",
                "connectionParameters": {
                    "url": f"file:data/geojson/{layer_name}.json",
                },
            }
        }
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(ds_url, json=ds_body, auth=(self.username, self.password))
            return {"status": "published" if resp.status_code in (201, 200) else "error", "code": resp.status_code, "layer": layer_name}

    def get_wms_leaflet_config(self, layer_name: str) -> dict:
        """Get Leaflet L.tileLayer.wms() configuration for a layer."""
        return {
            "url": self._ows_url("wms"),
            "options": {
                "layers": f"{self.workspace}:{layer_name}",
                "format": "image/png",
                "transparent": True,
                "version": "1.1.1",
                "attribution": "OSIRIS GeoServer",
            },
        }

    async def health_check(self) -> dict:
        """Check GeoServer connectivity."""
        if not self.available:
            return {"status": "not_configured"}
        try:
            url = self._rest_url("/about/version.json")
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(url, auth=(self.username, self.password))
                if resp.status_code == 200:
                    data = resp.json()
                    version = data.get("about", {}).get("resource", [{}])
                    gs_ver = next((r.get("Version", "unknown") for r in version if r.get("@name") == "GeoServer"), "unknown")
                    return {"status": "connected", "version": gs_ver}
                return {"status": "error", "code": resp.status_code}
        except Exception as e:
            return {"status": "unreachable", "error": str(e)}


geoserver_client = GeoServerClient()
