"""Token authentication and authorization for OSIRIS."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import time
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.config import settings

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

# Simple file-based user store (upgrade to DB later)
_USERS_FILE = "data/users.json"

def _load_users() -> dict:
    try:
        with open(_USERS_FILE, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        # First start with auth on: create the admin from ADMIN_PASSWORD. There is no default.
        if len(settings.admin_password) < 12:
            raise RuntimeError("Set ADMIN_PASSWORD (12 characters or more) before enabling auth")
        default_users = {
            "admin": {
                "password_hash": _hash_password(settings.admin_password),
                "role": "admin",
                "name": "Administrator",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        }
        _save_users(default_users)
        return default_users

def _save_users(users: dict):
    import os
    os.makedirs("data", exist_ok=True)
    with open(_USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${_scrypt(password, salt).hex()}"

def _check_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, digest = stored.split("$")
        return scheme == "scrypt" and hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), digest)
    except ValueError:
        return False

def check_auth_config() -> None:
    """Refuse to start with auth on and no real signing key."""
    if settings.auth_enabled:
        if len(settings.secret_key) < 32:
            raise RuntimeError("Set SECRET_KEY to a random value of 32 characters or more")
        _load_users()

def _create_token(username: str, role: str) -> str:
    """Create a simple JWT-like token (HMAC-SHA256 signed)."""
    import base64
    payload = {
        "sub": username,
        "role": role,
        "iat": int(time.time()),
        "exp": int(time.time()) + 86400 * 7,  # 7 days
    }
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature = hmac.new(settings.secret_key.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{signature}"

def _verify_token(token: str) -> dict | None:
    """Verify and decode a token."""
    if not settings.secret_key:
        return None
    try:
        import base64
        parts = token.split(".")
        if len(parts) != 2:
            return None
        payload_b64, signature = parts
        expected_sig = hmac.new(settings.secret_key.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected_sig):
            return None
        # Add padding back
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += "=" * padding
        payload = json.loads(base64.urlsafe_b64decode(payload_b64))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None

def authenticate(username: str, password: str) -> dict | None:
    """Authenticate a user and return token info."""
    users = _load_users()
    user = users.get(username)
    if not user:
        return None
    if not _check_password(password, user["password_hash"]):
        return None
    token = _create_token(username, user["role"])
    return {"token": token, "username": username, "role": user["role"], "name": user.get("name", username)}

def create_user(username: str, password: str, role: str = "analyst", name: str = "") -> bool:
    """Create a new user."""
    users = _load_users()
    if username in users:
        return False
    users[username] = {
        "password_hash": _hash_password(password),
        "role": role,
        "name": name or username,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_users(users)
    return True

def list_users() -> list[dict]:
    users = _load_users()
    return [{"username": k, "role": v["role"], "name": v.get("name", k), "created_at": v.get("created_at")} for k, v in users.items()]

def delete_user(username: str) -> bool:
    users = _load_users()
    if username not in users or username == "admin":
        return False
    del users[username]
    _save_users(users)
    return True

async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(security)) -> dict | None:
    """Dependency that returns current user or None if auth is disabled."""
    if not settings.auth_enabled:
        return {"sub": "anonymous", "role": "admin"}
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = _verify_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return payload

async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Dependency that requires admin role."""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
