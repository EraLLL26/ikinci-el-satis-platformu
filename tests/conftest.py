# Pytest ortak ayarlari: test istemcisi ve Playwright icin canli Flask sunucusu
import threading
import pytest
from werkzeug.serving import make_server

from backend.flask_app import create_app


@pytest.fixture()
def app(tmp_path):
    # Her test icin ayri gecici SQLite veritabani olusturur
    db_file = str(tmp_path / "test_ikinciel.db")
    return create_app({
        "TESTING": True,
        "DATABASE": db_file,
        "SECRET_KEY": "test-gizli-anahtar-32-karakterden-uzun",
        "SEED_ON_START": True,
    })


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth_client(app):
    # Normal kullanici ile giris yapmis test istemcisi
    c = app.test_client()
    res = c.post("/api/auth/login", json={"email": "demo@ikinciel.test", "password": "Test1234"})
    assert res.status_code == 200
    return c


@pytest.fixture()
def admin_client(app):
    # Admin rolu ile giris yapmis test istemcisi
    c = app.test_client()
    res = c.post("/api/auth/login", json={"email": "admin@ikinciel.test", "password": "Admin1234"})
    assert res.status_code == 200
    return c


@pytest.fixture()
def live_server_url(tmp_path):
    # Playwright tarayici testleri icin Flask'i bos bir yerel portta acar
    db_file = str(tmp_path / "e2e_ikinciel.db")
    flask_app = create_app({
        "TESTING": False,
        "DATABASE": db_file,
        "SECRET_KEY": "e2e-gizli-anahtar-32-karakterden-uzun",
        "SEED_ON_START": True,
    })
    server = make_server("127.0.0.1", 0, flask_app, threaded=True)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
