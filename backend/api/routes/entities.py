from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import Entity, Relationship, get_session
from backend.core.schemas import (
    EntityCreate,
    EntityResponse,
    RelationshipCreate,
    RelationshipResponse,
)

router = APIRouter(prefix="/entities", tags=["entities"])


def _entity_to_response(e: Entity) -> EntityResponse:
    return EntityResponse(
        id=e.id,
        name=e.name,
        entity_type=e.entity_type,
        aliases=json.loads(e.aliases) if e.aliases else [],
        metadata=json.loads(e.metadata_) if e.metadata_ else {},
        module_source=e.module_source,
        first_seen=e.first_seen,
        last_seen=e.last_seen,
        created_at=e.created_at,
    )


@router.get("", response_model=list[EntityResponse])
async def list_entities(
    search: str = Query("", description="Search by name or alias"),
    entity_type: str = Query("", description="Filter by type"),
    module: str = Query("", description="Filter by source module"),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_session),
):
    stmt = select(Entity)
    if search:
        stmt = stmt.where(Entity.name.ilike(f"%{search}%"))
    if entity_type:
        stmt = stmt.where(Entity.entity_type == entity_type)
    if module:
        stmt = stmt.where(Entity.module_source == module)
    stmt = stmt.order_by(Entity.last_seen.desc()).offset(offset).limit(limit)
    result = await db.execute(stmt)
    return [_entity_to_response(e) for e in result.scalars().all()]


@router.post("", response_model=EntityResponse)
async def create_entity(
    body: EntityCreate,
    db: AsyncSession = Depends(get_session),
):
    entity = Entity(
        name=body.name,
        entity_type=body.entity_type,
        aliases=json.dumps(body.aliases),
        metadata_=json.dumps(body.metadata),
        module_source=body.module_source,
    )
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return _entity_to_response(entity)


@router.get("/{entity_id}", response_model=EntityResponse)
async def get_entity(entity_id: int, db: AsyncSession = Depends(get_session)):
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Entity not found")
    return _entity_to_response(entity)


@router.get("/{entity_id}/graph")
async def get_entity_graph(
    entity_id: int,
    depth: int = Query(2, le=3),
    db: AsyncSession = Depends(get_session),
):
    """Get relationship graph around an entity (up to N hops)."""
    visited_ids = set()
    nodes = []
    edges = []
    queue = [entity_id]

    for hop in range(depth):
        next_queue = []
        for eid in queue:
            if eid in visited_ids:
                continue
            visited_ids.add(eid)

            # Fetch entity
            result = await db.execute(select(Entity).where(Entity.id == eid))
            entity = result.scalar_one_or_none()
            if entity:
                nodes.append({
                    "id": entity.id,
                    "name": entity.name,
                    "type": entity.entity_type,
                    "module": entity.module_source,
                })

            # Fetch relationships (both directions)
            for fk_col, other_col in [
                (Relationship.source_entity_id, Relationship.target_entity_id),
                (Relationship.target_entity_id, Relationship.source_entity_id),
            ]:
                result = await db.execute(
                    select(Relationship).where(fk_col == eid)
                )
                for rel in result.scalars().all():
                    other_id = getattr(rel, other_col.key)
                    edges.append({
                        "source": rel.source_entity_id,
                        "target": rel.target_entity_id,
                        "type": rel.rel_type,
                        "confidence": rel.confidence,
                    })
                    if other_id not in visited_ids:
                        next_queue.append(other_id)
        queue = next_queue

    return {"nodes": nodes, "edges": edges}


@router.post("/relationships", response_model=RelationshipResponse)
async def create_relationship(
    body: RelationshipCreate,
    db: AsyncSession = Depends(get_session),
):
    rel = Relationship(
        source_entity_id=body.source_entity_id,
        target_entity_id=body.target_entity_id,
        rel_type=body.rel_type,
        confidence=body.confidence,
        evidence=json.dumps(body.evidence),
        module_source=body.module_source,
    )
    db.add(rel)
    await db.commit()
    await db.refresh(rel)
    return RelationshipResponse(
        id=rel.id,
        source_entity_id=rel.source_entity_id,
        target_entity_id=rel.target_entity_id,
        rel_type=rel.rel_type,
        confidence=rel.confidence,
        evidence=json.loads(rel.evidence) if rel.evidence else [],
        module_source=rel.module_source,
        created_at=rel.created_at,
    )
