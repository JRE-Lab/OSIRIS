"""Database backup utilities for OSIRIS."""
from __future__ import annotations

import logging
import os
import shutil
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

BACKUP_DIR = "data/backups"
MAX_BACKUPS = 10


def create_backup(db_path: str = "data/osiris.db") -> str | None:
    """Create a timestamped backup of the SQLite database."""
    if not os.path.exists(db_path):
        logger.warning("Database file not found: %s", db_path)
        return None

    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(BACKUP_DIR, f"osiris_{timestamp}.db")

    try:
        shutil.copy2(db_path, backup_path)
        logger.info("Backup created: %s", backup_path)
        _cleanup_old_backups()
        return backup_path
    except Exception:
        logger.exception("Backup failed")
        return None


def _cleanup_old_backups():
    """Remove old backups keeping only MAX_BACKUPS."""
    if not os.path.exists(BACKUP_DIR):
        return
    backups = sorted(
        [f for f in os.listdir(BACKUP_DIR) if f.startswith("osiris_") and f.endswith(".db")],
        reverse=True,
    )
    for old in backups[MAX_BACKUPS:]:
        try:
            os.remove(os.path.join(BACKUP_DIR, old))
            logger.info("Removed old backup: %s", old)
        except Exception:
            pass


def list_backups() -> list[dict]:
    """List available backups."""
    if not os.path.exists(BACKUP_DIR):
        return []
    backups = []
    for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
        if f.startswith("osiris_") and f.endswith(".db"):
            path = os.path.join(BACKUP_DIR, f)
            backups.append({
                "filename": f,
                "path": path,
                "size_mb": round(os.path.getsize(path) / (1024 * 1024), 2),
                "created": datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc).isoformat(),
            })
    return backups


def restore_backup(backup_filename: str, db_path: str = "data/osiris.db") -> bool:
    """Restore a backup (creates a pre-restore backup first)."""
    backup_path = os.path.join(BACKUP_DIR, backup_filename)
    if not os.path.exists(backup_path):
        return False
    # Pre-restore safety backup
    create_backup(db_path)
    try:
        shutil.copy2(backup_path, db_path)
        logger.info("Restored from: %s", backup_filename)
        return True
    except Exception:
        logger.exception("Restore failed")
        return False
