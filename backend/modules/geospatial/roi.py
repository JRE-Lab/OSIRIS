"""Geospatial Region-of-Interest (ROI) management.

Provides CRUD for ROIs with bounding-box geometry, coordinate reference
system (CRS) metadata, and associated imagery configuration.  Used by
the geospatial module to define areas for satellite imagery collection,
change detection, and alerting.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


# ── enums ─────────────────────────────────────────

class CRS(str, Enum):
    """Common coordinate reference systems."""
    WGS84 = "EPSG:4326"         # standard lat/lon
    WEB_MERCATOR = "EPSG:3857"  # web mapping tiles
    UTM_AUTO = "UTM_AUTO"       # auto-select UTM zone from centroid


class ImagerySource(str, Enum):
    """Supported satellite imagery sources."""
    SENTINEL_2 = "sentinel_2"
    LANDSAT_8 = "landsat_8"
    LANDSAT_9 = "landsat_9"
    PLANET = "planet"
    MAXAR = "maxar"
    COPERNICUS = "copernicus"
    CUSTOM = "custom"


class ROIStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


# ── data structures ───────────────────────────────

@dataclass
class BoundingBox:
    """Axis-aligned bounding box in the specified CRS.

    For EPSG:4326 (WGS84):
      min_x = west longitude, max_x = east longitude
      min_y = south latitude,  max_y = north latitude
    """
    min_x: float
    min_y: float
    max_x: float
    max_y: float

    def __post_init__(self) -> None:
        if self.min_x > self.max_x:
            raise ValueError(f"min_x ({self.min_x}) > max_x ({self.max_x})")
        if self.min_y > self.max_y:
            raise ValueError(f"min_y ({self.min_y}) > max_y ({self.max_y})")

    @property
    def width(self) -> float:
        return self.max_x - self.min_x

    @property
    def height(self) -> float:
        return self.max_y - self.min_y

    @property
    def centroid(self) -> tuple[float, float]:
        return (
            (self.min_x + self.max_x) / 2.0,
            (self.min_y + self.max_y) / 2.0,
        )

    @property
    def area_deg2(self) -> float:
        """Approximate area in square degrees (only meaningful for EPSG:4326)."""
        return self.width * self.height

    def contains_point(self, x: float, y: float) -> bool:
        return self.min_x <= x <= self.max_x and self.min_y <= y <= self.max_y

    def intersects(self, other: BoundingBox) -> bool:
        return not (
            self.max_x < other.min_x
            or self.min_x > other.max_x
            or self.max_y < other.min_y
            or self.min_y > other.max_y
        )

    def to_dict(self) -> dict[str, float]:
        return {
            "min_x": self.min_x,
            "min_y": self.min_y,
            "max_x": self.max_x,
            "max_y": self.max_y,
        }

    @classmethod
    def from_dict(cls, d: dict[str, float]) -> BoundingBox:
        return cls(
            min_x=d["min_x"],
            min_y=d["min_y"],
            max_x=d["max_x"],
            max_y=d["max_y"],
        )


@dataclass
class ImageryConfig:
    """Configuration for imagery collection on an ROI."""
    source: ImagerySource = ImagerySource.SENTINEL_2
    bands: list[str] = field(default_factory=lambda: ["B04", "B03", "B02"])  # RGB default
    resolution_m: float = 10.0
    cloud_cover_max_pct: float = 20.0
    revisit_days: int = 5
    change_detection_enabled: bool = False
    change_threshold_pct: float = 15.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RegionOfInterest:
    """A geospatial ROI with bounding box, CRS, and imagery settings."""
    roi_id: str
    name: str
    description: str = ""
    bbox: BoundingBox = field(default_factory=lambda: BoundingBox(0, 0, 0, 0))
    crs: CRS = CRS.WGS84
    status: ROIStatus = ROIStatus.ACTIVE
    imagery: ImageryConfig = field(default_factory=ImageryConfig)
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = field(default_factory=dict)


# ── ROI manager ───────────────────────────────────

class ROIManager:
    """In-memory CRUD manager for Regions of Interest."""

    def __init__(self) -> None:
        self._rois: dict[str, RegionOfInterest] = {}

    # ── CREATE ────────────────────────────────────

    def create_roi(
        self,
        name: str,
        bbox: BoundingBox | dict[str, float],
        *,
        description: str = "",
        crs: CRS | str = CRS.WGS84,
        imagery: ImageryConfig | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> RegionOfInterest:
        """Create and register a new ROI."""
        roi_id = uuid.uuid4().hex[:12]

        if isinstance(bbox, dict):
            bbox = BoundingBox.from_dict(bbox)
        if isinstance(crs, str) and not isinstance(crs, CRS):
            crs = CRS(crs)

        roi = RegionOfInterest(
            roi_id=roi_id,
            name=name,
            description=description,
            bbox=bbox,
            crs=crs,
            imagery=imagery or ImageryConfig(),
            tags=tags or [],
            metadata=metadata or {},
        )
        self._rois[roi_id] = roi
        return roi

    # ── READ ──────────────────────────────────────

    def get_roi(self, roi_id: str) -> RegionOfInterest | None:
        return self._rois.get(roi_id)

    def get_by_name(self, name: str) -> RegionOfInterest | None:
        for roi in self._rois.values():
            if roi.name == name:
                return roi
        return None

    def list_rois(
        self,
        *,
        status: ROIStatus | None = None,
        tag: str | None = None,
    ) -> list[RegionOfInterest]:
        """List ROIs with optional status and tag filters."""
        results = list(self._rois.values())
        if status is not None:
            results = [r for r in results if r.status == status]
        if tag is not None:
            results = [r for r in results if tag in r.tags]
        return sorted(results, key=lambda r: r.name)

    def find_containing(self, lon: float, lat: float) -> list[RegionOfInterest]:
        """Find all active ROIs whose bounding box contains the given point."""
        return [
            roi for roi in self._rois.values()
            if roi.status == ROIStatus.ACTIVE and roi.bbox.contains_point(lon, lat)
        ]

    def find_intersecting(self, bbox: BoundingBox) -> list[RegionOfInterest]:
        """Find all ROIs whose bounding box intersects *bbox*."""
        return [
            roi for roi in self._rois.values()
            if roi.bbox.intersects(bbox)
        ]

    # ── UPDATE ────────────────────────────────────

    def update_roi(
        self,
        roi_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        bbox: BoundingBox | dict[str, float] | None = None,
        crs: CRS | str | None = None,
        status: ROIStatus | str | None = None,
        imagery: ImageryConfig | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> RegionOfInterest | None:
        """Update fields on an existing ROI."""
        roi = self._rois.get(roi_id)
        if roi is None:
            return None

        if name is not None:
            roi.name = name
        if description is not None:
            roi.description = description
        if bbox is not None:
            roi.bbox = BoundingBox.from_dict(bbox) if isinstance(bbox, dict) else bbox
        if crs is not None:
            roi.crs = CRS(crs) if isinstance(crs, str) else crs
        if status is not None:
            roi.status = ROIStatus(status) if isinstance(status, str) else status
        if imagery is not None:
            roi.imagery = imagery
        if tags is not None:
            roi.tags = tags
        if metadata is not None:
            roi.metadata.update(metadata)

        roi.updated_at = datetime.now(timezone.utc)
        return roi

    def update_imagery_config(
        self,
        roi_id: str,
        *,
        source: ImagerySource | str | None = None,
        bands: list[str] | None = None,
        resolution_m: float | None = None,
        cloud_cover_max_pct: float | None = None,
        revisit_days: int | None = None,
        change_detection_enabled: bool | None = None,
        change_threshold_pct: float | None = None,
    ) -> ImageryConfig | None:
        """Update imagery configuration for an ROI."""
        roi = self._rois.get(roi_id)
        if roi is None:
            return None

        img = roi.imagery
        if source is not None:
            img.source = ImagerySource(source) if isinstance(source, str) else source
        if bands is not None:
            img.bands = bands
        if resolution_m is not None:
            img.resolution_m = resolution_m
        if cloud_cover_max_pct is not None:
            img.cloud_cover_max_pct = cloud_cover_max_pct
        if revisit_days is not None:
            img.revisit_days = revisit_days
        if change_detection_enabled is not None:
            img.change_detection_enabled = change_detection_enabled
        if change_threshold_pct is not None:
            img.change_threshold_pct = change_threshold_pct

        roi.updated_at = datetime.now(timezone.utc)
        return img

    # ── DELETE ────────────────────────────────────

    def delete_roi(self, roi_id: str) -> bool:
        return self._rois.pop(roi_id, None) is not None

    def archive_roi(self, roi_id: str) -> bool:
        """Soft-delete: set status to ARCHIVED."""
        roi = self._rois.get(roi_id)
        if roi is None:
            return False
        roi.status = ROIStatus.ARCHIVED
        roi.updated_at = datetime.now(timezone.utc)
        return True

    # ── introspection ─────────────────────────────

    @property
    def count(self) -> int:
        return len(self._rois)

    @property
    def active_count(self) -> int:
        return sum(1 for r in self._rois.values() if r.status == ROIStatus.ACTIVE)
