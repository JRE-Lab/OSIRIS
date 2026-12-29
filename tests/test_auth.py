import json

import pytest
from starlette.websockets import WebSocketDisconnect

from backend.core import auth
from backend.core.config import settings

PASSWORD = "correct horse battery"


def test_auth_will_not_start_without_a_key_or_password(auth_on, monkeypatch):
    monkeypatch.setattr(settings, "secret_key", "short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        auth.check_auth_config()
    monkeypatch.setattr(settings, "secret_key", "k" * 40)
    monkeypatch.setattr(settings, "admin_password", "")
    with pytest.raises(RuntimeError, match="ADMIN_PASSWORD"):
        auth.check_auth_config()


def test_passwords_are_salted_and_not_stored(auth_on):
    auth.check_auth_config()
    stored = json.load(open("data/users.json"))["admin"]["password_hash"]
    assert PASSWORD not in stored
    assert auth._hash_password(PASSWORD) != auth._hash_password(PASSWORD)


def test_login_and_protected_routes(auth_on, client):
    assert client.get("/api/feeds/status").status_code == 401
    assert client.get("/api/integrations/status").status_code == 401
    assert client.get("/api/admin/audit").status_code == 401
    assert client.get("/api/health").status_code == 200

    bad = client.post("/api/auth/login", json={"username": "admin", "password": "osiris-admin"})
    assert bad.status_code == 401
    good = client.post("/api/auth/login", json={"username": "admin", "password": PASSWORD})
    headers = {"Authorization": f"Bearer {good.json()['token']}"}
    assert client.get("/api/feeds/status", headers=headers).status_code == 200


def test_changed_or_expired_tokens_are_refused(auth_on, monkeypatch):
    token = auth._create_token("admin", "admin")
    assert auth._verify_token(token)["sub"] == "admin"
    assert auth._verify_token(token[:-1] + ("0" if token[-1] != "0" else "1")) is None
    now = auth.time.time()
    monkeypatch.setattr(auth.time, "time", lambda: now + 8 * 86400)
    assert auth._verify_token(token) is None


def test_analyst_cannot_use_admin_routes(auth_on, client):
    headers = {"Authorization": f"Bearer {auth._create_token('sam', 'analyst')}"}
    assert client.get("/api/admin/audit", headers=headers).status_code == 403


def test_websocket_needs_a_token(auth_on, client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/dashboard"):
            pass
    with client.websocket_connect(f"/ws/dashboard?token={auth._create_token('admin', 'admin')}"):
        pass


def test_restore_rejects_paths_outside_the_backup_folder(client):
    assert client.post("/api/admin/backups/..%5Cother.db/restore").status_code == 400
