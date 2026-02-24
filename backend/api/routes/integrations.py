"""Integration status and control API routes."""
from __future__ import annotations
import json

from fastapi import APIRouter, Depends, Query, Body
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import Entity, Relationship, Signal, get_session
from backend.integrations.misp_client import misp_client
from backend.integrations.opencti_client import opencti_client
from backend.integrations.shodan_client import shodan_client
from backend.integrations.thehive_client import thehive_client
from backend.integrations.spiderfoot_client import spiderfoot_client
from backend.integrations.geoserver_client import geoserver_client
from backend.integrations.metabase_client import metabase_client
from backend.integrations.maltego_client import maltego_server
from backend.integrations.sigma_engine import sigma_engine
from backend.integrations.yara_engine import yara_engine

router = APIRouter(prefix="/integrations", tags=["integrations"])


# ──────────────────────────────────────────────
# Status
# ──────────────────────────────────────────────

@router.get("/status")
async def integration_status():
    """Check which external integrations are configured and available."""
    return {
        "misp": {"configured": misp_client.available, "url": misp_client.base_url or None},
        "opencti": {"configured": opencti_client.available, "url": opencti_client.base_url or None},
        "shodan": {"configured": shodan_client.available},
        "thehive": {"configured": thehive_client.available, "url": thehive_client.base_url or None},
        "spiderfoot": {"configured": spiderfoot_client.available, "url": spiderfoot_client.base_url or None},
        "geoserver": {"configured": geoserver_client.available, "url": geoserver_client.base_url or None},
        "metabase": {"configured": metabase_client.available, "url": metabase_client.base_url or None},
        "maltego": {"configured": True, "type": "local_transforms"},
        "sigma": {"configured": sigma_engine.available, "rule_count": sigma_engine.rule_count},
        "yara": {"configured": yara_engine.available, "native": yara_engine.native_yara, "rule_count": yara_engine.rule_count},
    }


# ──────────────────────────────────────────────
# Shodan
# ──────────────────────────────────────────────

@router.get("/shodan/host/{ip}")
async def shodan_host_lookup(ip: str):
    if not shodan_client.available:
        return {"error": "Shodan API key not configured"}
    return await shodan_client.host_info(ip)


@router.get("/shodan/search")
async def shodan_search(query: str = ""):
    if not shodan_client.available:
        return {"error": "Shodan API key not configured"}
    return await shodan_client.search(query)


# ──────────────────────────────────────────────
# MISP
# ──────────────────────────────────────────────

@router.get("/misp/events")
async def misp_search(keyword: str = "", limit: int = 25):
    if not misp_client.available:
        return {"error": "MISP not configured"}
    return await misp_client.search_events(keyword, limit)


# ──────────────────────────────────────────────
# OpenCTI
# ──────────────────────────────────────────────

@router.get("/opencti/indicators")
async def opencti_indicators(keyword: str = "", limit: int = 25):
    if not opencti_client.available:
        return {"error": "OpenCTI not configured"}
    return await opencti_client.search_indicators(keyword, limit)


@router.get("/opencti/threat-actors")
async def opencti_threat_actors(keyword: str = "", limit: int = 25):
    if not opencti_client.available:
        return {"error": "OpenCTI not configured"}
    return await opencti_client.search_threat_actors(keyword, limit)


# ──────────────────────────────────────────────
# SpiderFoot
# ──────────────────────────────────────────────

@router.get("/spiderfoot/scans")
async def spiderfoot_scans():
    if not spiderfoot_client.available:
        return {"error": "SpiderFoot not configured"}
    return await spiderfoot_client.list_scans()


@router.post("/spiderfoot/scan")
async def spiderfoot_start_scan(target: str = "", modules: str = ""):
    if not spiderfoot_client.available:
        return {"error": "SpiderFoot not configured"}
    mod_list = [m.strip() for m in modules.split(",") if m.strip()] if modules else None
    return await spiderfoot_client.start_scan(target, mod_list)


# ──────────────────────────────────────────────
# Maltego CE — Local Transform Endpoints
# ──────────────────────────────────────────────

@router.get("/maltego/config")
async def maltego_config():
    """Get Maltego CE local transform configuration."""
    return maltego_server.generate_maltego_config()


@router.get("/maltego/search")
async def maltego_search_entity(value: str = "", db: AsyncSession = Depends(get_session)):
    """Maltego transform: search OSIRIS entities by name."""
    stmt = select(Entity).where(Entity.name.ilike(f"%{value}%")).limit(100)
    result = await db.execute(stmt)
    entities = [
        {
            "name": e.name,
            "entity_type": e.entity_type,
            "module_source": e.module_source,
            "first_seen": str(e.first_seen) if e.first_seen else "",
            "last_seen": str(e.last_seen) if e.last_seen else "",
            "aliases": json.loads(e.aliases) if e.aliases else [],
            "confidence": 100,
        }
        for e in result.scalars().all()
    ]
    xml = maltego_server.entity_to_maltego_xml(entities)
    return Response(content=xml, media_type="application/xml")


@router.get("/maltego/relationships")
async def maltego_relationships(value: str = "", db: AsyncSession = Depends(get_session)):
    """Maltego transform: get entity relationships."""
    # Find entity by name
    stmt = select(Entity).where(Entity.name.ilike(f"%{value}%")).limit(1)
    result = await db.execute(stmt)
    entity = result.scalars().first()
    if not entity:
        xml = maltego_server.relationships_to_maltego_xml([])
        return Response(content=xml, media_type="application/xml")

    # Get relationships
    stmt = select(Relationship).where(
        (Relationship.source_entity_id == entity.id) | (Relationship.target_entity_id == entity.id)
    ).limit(100)
    result = await db.execute(stmt)
    rels = []
    for r in result.scalars().all():
        # Resolve target entity name
        target_id = r.target_entity_id if r.source_entity_id == entity.id else r.source_entity_id
        target_stmt = select(Entity).where(Entity.id == target_id)
        target_result = await db.execute(target_stmt)
        target = target_result.scalars().first()
        rels.append({
            "target_name": target.name if target else f"Entity#{target_id}",
            "rel_type": r.rel_type,
            "confidence": r.confidence,
            "module_source": r.module_source,
            "source_name": entity.name,
        })
    xml = maltego_server.relationships_to_maltego_xml(rels)
    return Response(content=xml, media_type="application/xml")


@router.get("/maltego/signals")
async def maltego_signals(value: str = "", db: AsyncSession = Depends(get_session)):
    """Maltego transform: get signals mentioning an entity."""
    stmt = select(Signal).where(Signal.summary.ilike(f"%{value}%")).order_by(Signal.severity.desc()).limit(50)
    result = await db.execute(stmt)
    entities = [
        {
            "name": f"[{s.module}] {s.summary[:80]}",
            "entity_type": "signal",
            "module_source": s.module,
            "first_seen": str(s.timestamp),
            "confidence": s.severity * 20,
        }
        for s in result.scalars().all()
    ]
    xml = maltego_server.entity_to_maltego_xml(entities)
    return Response(content=xml, media_type="application/xml")


# ──────────────────────────────────────────────
# Sigma Rules
# ──────────────────────────────────────────────

@router.get("/sigma/rules")
async def sigma_list_rules(level: str = "", tag: str = ""):
    """List loaded Sigma rules."""
    return {"rules": sigma_engine.get_rules(level=level, tag=tag), "total": sigma_engine.rule_count}


@router.post("/sigma/rules")
async def sigma_add_rule(rule: dict = Body(...)):
    """Add a Sigma rule from JSON/YAML dict."""
    try:
        r = sigma_engine.load_rule_from_dict(rule)
        return {"status": "loaded", "rule": r.to_dict()}
    except Exception as e:
        return {"error": str(e)}


@router.delete("/sigma/rules/{rule_id}")
async def sigma_delete_rule(rule_id: str):
    """Delete a Sigma rule by ID."""
    deleted = sigma_engine.delete_rule(rule_id)
    return {"deleted": deleted, "rule_id": rule_id}


@router.post("/sigma/scan")
async def sigma_scan_signals(
    module: str = "",
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_session),
):
    """Scan recent signals against loaded Sigma rules."""
    if sigma_engine.rule_count == 0:
        return {"error": "No Sigma rules loaded. POST rules to /api/integrations/sigma/rules first."}

    stmt = select(Signal)
    if module:
        stmt = stmt.where(Signal.module == module)
    stmt = stmt.order_by(Signal.timestamp.desc()).limit(limit)
    result = await db.execute(stmt)
    signals = [
        {
            "id": s.id,
            "module": s.module,
            "category": s.category,
            "severity": s.severity,
            "location": s.location,
            "timestamp": str(s.timestamp),
            "summary": s.summary,
            "raw_data": json.loads(s.raw_data) if isinstance(s.raw_data, str) else (s.raw_data or {}),
        }
        for s in result.scalars().all()
    ]
    matches = sigma_engine.scan_signals(signals)
    return {"scanned": len(signals), "matches": len(matches), "results": matches}


@router.post("/sigma/reload")
async def sigma_reload_rules(path: str = ""):
    """Reload Sigma rules from directory."""
    count = sigma_engine.load_rules_from_dir(path or None)
    return {"loaded": count, "total": sigma_engine.rule_count}


# ──────────────────────────────────────────────
# YARA
# ──────────────────────────────────────────────

@router.get("/yara/rules")
async def yara_list_rules():
    """List loaded YARA rules."""
    return {"rules": yara_engine.get_rules(), "total": yara_engine.rule_count, "native": yara_engine.native_yara}


@router.post("/yara/rules")
async def yara_add_rule(name: str = "", source: str = Body(..., media_type="text/plain")):
    """Add a YARA rule from source string."""
    try:
        yara_engine.load_rule_string(name or "api_rule", source)
        return {"status": "loaded", "name": name, "total": yara_engine.rule_count}
    except ValueError as e:
        return {"error": str(e)}


@router.delete("/yara/rules/{name}")
async def yara_delete_rule(name: str):
    """Delete a YARA rule by name."""
    deleted = yara_engine.delete_rule(name)
    return {"deleted": deleted, "name": name}


@router.post("/yara/scan")
async def yara_scan_signals(
    module: str = "",
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_session),
):
    """Scan recent signals against loaded YARA rules."""
    if yara_engine.rule_count == 0:
        return {"error": "No YARA rules loaded. POST rules to /api/integrations/yara/rules first."}

    stmt = select(Signal)
    if module:
        stmt = stmt.where(Signal.module == module)
    stmt = stmt.order_by(Signal.timestamp.desc()).limit(limit)
    result = await db.execute(stmt)
    signals = [
        {
            "id": s.id,
            "module": s.module,
            "category": s.category,
            "severity": s.severity,
            "location": s.location,
            "summary": s.summary,
            "raw_data": json.loads(s.raw_data) if isinstance(s.raw_data, str) else (s.raw_data or {}),
        }
        for s in result.scalars().all()
    ]
    matches = yara_engine.scan_signals(signals)
    return {"scanned": len(signals), "matches": len(matches), "results": matches}


@router.post("/yara/scan-text")
async def yara_scan_text(text: str = Body(..., media_type="text/plain")):
    """Scan raw text against YARA rules."""
    matches = yara_engine.scan_text(text)
    return {"matches": matches, "count": len(matches)}


@router.post("/yara/reload")
async def yara_reload_rules(path: str = ""):
    """Reload YARA rules from directory."""
    count = yara_engine.load_rules_from_dir(path or None)
    return {"loaded": count, "total": yara_engine.rule_count}


# ──────────────────────────────────────────────
# GeoServer
# ──────────────────────────────────────────────

@router.get("/geoserver/health")
async def geoserver_health():
    """Check GeoServer connectivity."""
    return await geoserver_client.health_check()


@router.get("/geoserver/layers")
async def geoserver_layers():
    """List GeoServer layers in the OSIRIS workspace."""
    if not geoserver_client.available:
        return {"error": "GeoServer not configured"}
    return await geoserver_client.list_layers()


@router.get("/geoserver/layer/{layer_name}")
async def geoserver_layer_info(layer_name: str):
    """Get layer details."""
    return await geoserver_client.get_layer_info(layer_name)


@router.get("/geoserver/wms-url")
async def geoserver_wms_url(layer: str = "", west: float = -180, south: float = -90, east: float = 180, north: float = 90):
    """Generate WMS GetMap URL for Leaflet integration."""
    bbox = {"west": west, "south": south, "east": east, "north": north}
    url = await geoserver_client.get_wms_url(layer, bbox=bbox)
    leaflet_config = geoserver_client.get_wms_leaflet_config(layer)
    return {"wms_url": url, "leaflet_config": leaflet_config}


@router.get("/geoserver/wfs/{layer_name}")
async def geoserver_wfs_features(layer_name: str, max_features: int = 100):
    """Query WFS vector features."""
    return await geoserver_client.get_wfs_features(layer_name, max_features=max_features)


@router.post("/geoserver/workspace")
async def geoserver_create_workspace():
    """Create the OSIRIS workspace."""
    return await geoserver_client.create_workspace()


# ──────────────────────────────────────────────
# Metabase
# ──────────────────────────────────────────────

@router.get("/metabase/health")
async def metabase_health():
    """Check Metabase connectivity."""
    return await metabase_client.health_check()


@router.get("/metabase/dashboards")
async def metabase_dashboards():
    """List Metabase dashboards."""
    if not metabase_client.available:
        return {"error": "Metabase not configured"}
    return await metabase_client.list_dashboards()


@router.get("/metabase/dashboards/{dashboard_id}")
async def metabase_dashboard(dashboard_id: int):
    """Get dashboard details."""
    return await metabase_client.get_dashboard(dashboard_id)


@router.get("/metabase/cards")
async def metabase_cards():
    """List saved questions/cards."""
    if not metabase_client.available:
        return {"error": "Metabase not configured"}
    return await metabase_client.list_cards()


@router.post("/metabase/cards/{card_id}/query")
async def metabase_run_card(card_id: int):
    """Execute a saved question."""
    return await metabase_client.run_card(card_id)


@router.get("/metabase/databases")
async def metabase_databases():
    """List databases in Metabase."""
    if not metabase_client.available:
        return {"error": "Metabase not configured"}
    return await metabase_client.list_databases()


@router.post("/metabase/setup-osiris")
async def metabase_setup_osiris():
    """Add OSIRIS SQLite database to Metabase."""
    return await metabase_client.add_osiris_database()


@router.get("/metabase/guide")
async def metabase_guide():
    """Get Metabase setup guide for OSIRIS."""
    return metabase_client.get_connection_guide()
