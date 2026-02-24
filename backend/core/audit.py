"""Audit logging for OSIRIS — tracks user actions for accountability."""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

_AUDIT_FILE = "data/audit.jsonl"

def log_action(
    user: str,
    action: str,
    resource: str = "",
    details: dict | None = None,
    ip_address: str = "",
):
    """Log an audit event to the JSONL audit trail."""
    os.makedirs("data", exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user": user,
        "action": action,
        "resource": resource,
        "details": details or {},
        "ip_address": ip_address,
    }
    try:
        with open(_AUDIT_FILE, "a") as f:
            f.write(json.dumps(event) + "\n")
    except Exception:
        logger.exception("Failed to write audit log")

def get_recent_events(limit: int = 100) -> list[dict]:
    """Read recent audit events."""
    try:
        with open(_AUDIT_FILE, "r") as f:
            lines = f.readlines()
        events = []
        for line in reversed(lines[-limit:]):
            try:
                events.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue
        return events
    except FileNotFoundError:
        return []

def get_user_events(username: str, limit: int = 50) -> list[dict]:
    """Get events for a specific user."""
    all_events = get_recent_events(limit * 5)
    return [e for e in all_events if e.get("user") == username][:limit]
