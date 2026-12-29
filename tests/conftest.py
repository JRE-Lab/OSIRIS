import pytest
from fastapi.testclient import TestClient

from backend.core.config import settings


@pytest.fixture(autouse=True)
def clean_folder(tmp_path, monkeypatch):
    """Keep user files and logs written by a test out of the project folder."""
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def client():
    """The API without its start-up tasks, so no feed touches the network."""
    from backend.main import app

    return TestClient(app)


@pytest.fixture
def auth_on(monkeypatch):
    monkeypatch.setattr(settings, "auth_enabled", True)
    monkeypatch.setattr(settings, "secret_key", "k" * 40)
    monkeypatch.setattr(settings, "admin_password", "correct horse battery")
