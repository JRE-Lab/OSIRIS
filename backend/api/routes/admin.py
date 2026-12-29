"""Admin API routes — audit logs, backup management."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException

from backend.core.auth import require_admin
from backend.core.audit import get_recent_events, get_user_events
from backend.core.backup import create_backup, list_backups, restore_backup

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/audit")
async def audit_log(limit: int = 100, admin: dict = Depends(require_admin)):
    return get_recent_events(limit)

@router.get("/audit/{username}")
async def user_audit(username: str, limit: int = 50, admin: dict = Depends(require_admin)):
    return get_user_events(username, limit)

@router.get("/backups")
async def get_backups(admin: dict = Depends(require_admin)):
    return list_backups()

@router.post("/backups")
async def trigger_backup(admin: dict = Depends(require_admin)):
    path = create_backup()
    if not path:
        return {"error": "Backup failed"}
    return {"message": "Backup created", "path": path}

@router.post("/backups/{filename}/restore")
async def do_restore(filename: str, admin: dict = Depends(require_admin)):
    if not re.fullmatch(r"osiris_\d{8}_\d{6}\.db", filename):
        raise HTTPException(status_code=400, detail="Invalid backup name")
    if restore_backup(filename):
        return {"message": f"Restored from {filename}"}
    return {"error": "Restore failed"}
