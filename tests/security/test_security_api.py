"""Güvenlik Testleri — SQL Injection, Yetkisiz Erişim (401), IDOR, Cookie & Başlık Kontrolleri."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.security


def test_sqli_in_search_query_returns_safe_empty_result(client):
    res = client.get("/api/listings?q=' OR 1=1 --")
    assert res.status_code == 200
    assert res.get_json()["total"] == 0


def test_sqli_in_sort_and_category_rejected_with_400(client):
    r_sort = client.get("/api/listings?sort=Price;DROP TABLE Users")
    assert r_sort.status_code == 400
    assert "sort" in r_sort.get_json()["errors"]

    r_cat = client.get("/api/listings?categoryId=1 UNION SELECT * FROM Users")
    assert r_cat.status_code == 400
    assert "categoryId" in r_cat.get_json()["errors"]


def test_unauthorized_favorites_endpoints_return_401(client):
    assert client.get("/api/favorites").status_code == 401
    assert client.post("/api/favorites/1").status_code == 401
    assert client.delete("/api/favorites/1").status_code == 401
    assert client.put("/api/favorites/reorder", json={"listingIds": [1]}).status_code == 401


def test_idor_reorder_cannot_modify_another_users_favorites(app, auth_client):
    # Başka bir kullanıcının (satici1) mevcut favori sırasını oku
    conn = _connect(app.config["DATABASE"])
    u1_id = conn.execute(
        "SELECT UserId FROM Users WHERE Email = 'satici1@ikinciel.test'"
    ).fetchone()["UserId"]
    before = [
        (r["ListingId"], r["FavoriteOrder"])
        for r in conn.execute(
            "SELECT ListingId, FavoriteOrder FROM Favorites WHERE UserId = ? ORDER BY FavoriteOrder ASC",
            (u1_id,),
        ).fetchall()
    ]
    conn.close()

    # demo kullanıcısı satici1'in favori ilanlarını ters sırayla göndermeye çalışsın
    target_ids = [lid for lid, _ in reversed(before)]
    res = auth_client.put("/api/favorites/reorder", json={"listingIds": target_ids})
    assert res.status_code == 200

    # satici1'in sırası kesinlikle değişmemiş olmalı
    conn = _connect(app.config["DATABASE"])
    after = [
        (r["ListingId"], r["FavoriteOrder"])
        for r in conn.execute(
            "SELECT ListingId, FavoriteOrder FROM Favorites WHERE UserId = ? ORDER BY FavoriteOrder ASC",
            (u1_id,),
        ).fetchall()
    ]
    conn.close()
    assert after == before


def test_cannot_favorite_deleted_listing(app, auth_client):
    conn = _connect(app.config["DATABASE"])
    conn.execute("UPDATE Listings SET Status = 'Deleted' WHERE ListingId = 6")
    conn.commit()
    conn.close()

    res = auth_client.post("/api/favorites/6")
    assert res.status_code == 404


def test_auth_cookie_flags_and_security_headers(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "demo@ikinciel.test", "password": "Test1234"},
    )
    assert res.status_code == 200
    set_cookie = res.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=Strict" in set_cookie
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "SAMEORIGIN"
