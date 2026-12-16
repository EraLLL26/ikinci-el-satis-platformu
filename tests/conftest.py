"""Pytest ortak fixture'ları: izole Flask test istemcisi ve Playwright için canlı sunucu."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Iterator

import pytest
from werkzeug.serving import make_server

from backend.flask_app import create_app


@pytest.fixture()
def app(tmp_path: Path):
    db_file = tmp_path / "test_ikinciel.db"
    flask_app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_file),
            "SECRET_KEY": "test-secret-key-at-least-32-characters-long",
            "COOKIE_SECURE": False,
            "SEED_ON_START": True,
        }
    )
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_client(app):
    c = app.test_client()
    res = c.post(
        "/api/auth/login",
        json={"email": "demo@ikinciel.test", "password": "Test1234"},
    )
    assert res.status_code == 200
    return c


@pytest.fixture()
def admin_client(app):
    c = app.test_client()
    res = c.post(
        "/api/auth/login",
        json={"email": "admin@ikinciel.test", "password": "Admin1234"},
    )
    assert res.status_code == 200
    return c


@pytest.fixture()
def live_server_url(tmp_path: Path) -> Iterator[str]:
    """Playwright E2E testleri için izole veritabanlı gerçek Flask HTTP sunucusu başlatır."""
    db_file = tmp_path / "e2e_ikinciel.db"
    flask_app = create_app(
        {
            "TESTING": False,
            "DATABASE": str(db_file),
            "SECRET_KEY": "e2e-secret-key-at-least-32-characters-long",
            "COOKIE_SECURE": False,
            "SEED_ON_START": True,
        }
    )
    server = make_server("127.0.0.1", 0, flask_app, threaded=True)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
