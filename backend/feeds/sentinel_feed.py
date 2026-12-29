"""Copernicus Sentinel-2 satellite imagery monitoring feed."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

import httpx

from backend.core.config import settings
from backend.feeds.base import BaseFeed

logger = logging.getLogger(__name__)

# Copernicus Data Space Ecosystem (CDSE) API
CDSE_TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
CDSE_CATALOG_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"


class SentinelFeed(BaseFeed):
    name = "sentinel"
    interval_seconds = 3600 * 6  # Every 6 hours
    enabled = True

    def __init__(self):
        super().__init__()
        self._token: str = ""
        self._token_expiry: float = 0
        self._monitored_rois: list[dict] = []

    async def _get_token(self) -> str | None:
        """Get CDSE access token."""
        if not settings.copernicus_username or not settings.copernicus_password:
            return None

        import time
        if self._token and time.time() < self._token_expiry:
            return self._token

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(CDSE_TOKEN_URL, data={
                    "grant_type": "password",
                    "username": settings.copernicus_username,
                    "password": settings.copernicus_password,
                    "client_id": "cdse-public",
                })
                resp.raise_for_status()
                data = resp.json()
                self._token = data["access_token"]
                self._token_expiry = time.time() + data.get("expires_in", 600) - 60
                return self._token
        except Exception as e:
            logger.warning("Copernicus auth failed: %s", e)
            return None

    async def fetch(self) -> list[dict]:
        """Search for recent Sentinel-2 imagery over monitored ROIs."""
        token = await self._get_token()
        if not token:
            self.is_sample = True
            return self._fetch_demo()

        self.is_sample = False

        results = []
        # Load ROIs from geospatial module
        try:
            from backend.core.database import GeospatialROI, async_session
            from sqlalchemy import select
            async with async_session() as db:
                rois = await db.execute(select(GeospatialROI).where(GeospatialROI.alert_enabled == True))
                self._monitored_rois = [
                    {"id": r.id, "name": r.name, "bbox": json.loads(r.bbox) if r.bbox else {}}
                    for r in rois.scalars().all()
                ]
        except Exception:
            pass

        if not self._monitored_rois:
            # Default ROIs for demo
            self._monitored_rois = [
                {"id": 0, "name": "Eastern Mediterranean", "bbox": {"west": 30, "south": 33, "east": 36, "north": 37}},
                {"id": 0, "name": "South China Sea", "bbox": {"west": 110, "south": 8, "east": 118, "north": 16}},
            ]

        end_date = datetime.now(timezone.utc)
        start_date = end_date - timedelta(days=5)

        for roi in self._monitored_rois[:5]:  # Max 5 ROIs per cycle
            bbox = roi.get("bbox", {})
            if not all(k in bbox for k in ("west", "south", "east", "north")):
                continue

            # OData filter for Sentinel-2 L2A
            footprint = f"OData.CSC.Intersects(area=geography'SRID=4326;POLYGON(({bbox['west']} {bbox['south']},{bbox['east']} {bbox['south']},{bbox['east']} {bbox['north']},{bbox['west']} {bbox['north']},{bbox['west']} {bbox['south']}))')"

            filter_str = (
                f"Collection/Name eq 'SENTINEL-2' and "
                f"Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' and att/OData.CSC.DoubleAttribute/Value lt 30) and "
                f"ContentDate/Start gt {start_date.strftime('%Y-%m-%dT00:00:00.000Z')} and "
                f"ContentDate/Start lt {end_date.strftime('%Y-%m-%dT23:59:59.999Z')} and "
                f"{footprint}"
            )

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.get(
                        CDSE_CATALOG_URL,
                        params={"$filter": filter_str, "$top": 5, "$orderby": "ContentDate/Start desc"},
                        headers={"Authorization": f"Bearer {token}"},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    for product in data.get("value", []):
                        results.append({
                            "roi_name": roi["name"],
                            "roi_id": roi["id"],
                            "product_id": product.get("Id", ""),
                            "product_name": product.get("Name", ""),
                            "sensing_date": product.get("ContentDate", {}).get("Start", ""),
                            "cloud_cover": next(
                                (a["Value"] for a in product.get("Attributes", []) if a.get("Name") == "cloudCover"),
                                None
                            ),
                            "footprint": product.get("Footprint", ""),
                            "size_mb": round(product.get("ContentLength", 0) / (1024 * 1024), 1),
                        })
            except Exception as e:
                logger.debug("Sentinel search failed for %s: %s", roi["name"], e)

        return results

    def _fetch_demo(self) -> list[dict]:
        """Generate demo satellite imagery results."""
        import random
        now = datetime.now(timezone.utc)
        demos = [
            {"roi_name": "Eastern Mediterranean", "product_name": f"S2B_MSIL2A_{now.strftime('%Y%m%d')}T083559_N0509_R064_T36SYC", "cloud_cover": random.uniform(5, 25)},
            {"roi_name": "South China Sea", "product_name": f"S2A_MSIL2A_{now.strftime('%Y%m%d')}T025551_N0509_R032_T49QGD", "cloud_cover": random.uniform(10, 40)},
            {"roi_name": "Persian Gulf", "product_name": f"S2B_MSIL2A_{now.strftime('%Y%m%d')}T064629_N0509_R020_T39RYH", "cloud_cover": random.uniform(0, 15)},
        ]
        return [
            {**d, "product_id": f"demo-{i}", "roi_id": 0, "sensing_date": (now - timedelta(hours=random.randint(6, 72))).isoformat(), "footprint": "", "size_mb": random.uniform(500, 900)}
            for i, d in enumerate(demos)
        ]

    async def normalize(self, raw: list[dict]) -> list[dict]:
        """Normalize satellite search results to signals."""
        now = datetime.now(timezone.utc)
        signals = []

        for item in raw:
            cloud = item.get("cloud_cover")
            cloud_str = f", {cloud:.0f}% cloud" if cloud is not None else ""
            severity = 2 if (cloud or 100) < 15 else 1  # Low cloud = better imagery

            signals.append({
                "module": "geospatial",
                "category": "satellite_imagery",
                "severity": severity,
                "location": item.get("roi_name", "Unknown"),
                "timestamp": now,
                "summary": f"Sentinel-2 imagery available: {item.get('product_name', 'Unknown')} over {item.get('roi_name', 'Unknown')}{cloud_str}. Size: {item.get('size_mb', 0):.0f}MB",
                "raw_data": item,
                "entity_ids": [],
                "feed_source": "sentinel",
            })

        return signals
