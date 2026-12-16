"""Hafta 3 Güvenlik & Yetkilendirme Testleri — RBAC (401/403), Engelli Kullanıcı, Sepet Çakışma Kontrolü."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.security


def test_unauthenticated_cart_orders_and_admin_return_401(client):
    assert client.get("/api/cart").status_code == 401
    assert client.post("/api/cart/1").status_code == 401
    assert client.post("/api/cart/checkout", json={}).status_code == 401
    assert client.get("/api/orders").status_code == 401

    assert client.get("/api/admin/overview").status_code == 401
    assert client.get("/api/admin/users").status_code == 401
    assert client.get("/api/admin/reports/category-sales").status_code == 401
    assert client.get("/api/admin/conversations").status_code == 401
    assert client.get("/api/admin/complaints").status_code == 401


def test_normal_user_gets_403_on_all_admin_endpoints(auth_client):
    assert auth_client.get("/api/admin/overview").status_code == 403
    assert auth_client.get("/api/admin/users").status_code == 403
    assert auth_client.put("/api/admin/users/1", json={"isBanned": True}).status_code == 403
    assert auth_client.get("/api/admin/reports/category-sales").status_code == 403
    assert auth_client.get("/api/admin/banned-words").status_code == 403
    assert auth_client.post("/api/admin/banned-words", json={"word": "testkelime"}).status_code == 403
    assert auth_client.get("/api/admin/conversations").status_code == 403
    assert auth_client.post("/api/admin/conversations/scan").status_code == 403
    assert auth_client.get("/api/admin/complaints").status_code == 403
    assert auth_client.put("/api/admin/complaints/1", json={"status": "Reviewed"}).status_code == 403
    assert auth_client.get("/api/admin/popular-listings").status_code == 403


def test_banned_user_loses_session_and_cannot_login(app, auth_client, admin_client):
    demo_id = auth_client.get("/api/users/me").get_json()["id"]
    assert admin_client.put(f"/api/admin/users/{demo_id}", json={"isBanned": True, "banReason": "İhlal"}).status_code == 200

    # Mevcut oturum anında 403 dönmeli
    assert auth_client.get("/api/cart").status_code == 403

    # Tekrar giriş denemesi 403 dönmeli
    fresh = app.test_client()
    r_login = fresh.post("/api/auth/login", json={"email": "demo@ikinciel.test", "password": "Test1234"})
    assert r_login.status_code == 403


def test_cannot_add_sold_or_deleted_listing_to_cart(app, auth_client):
    conn = _connect(app.config["DATABASE"])
    conn.execute("UPDATE Listings SET Status = 'Deleted' WHERE ListingId = 9")
    conn.commit()
    conn.close()

    assert auth_client.post("/api/cart/9").status_code == 404


def test_checkout_conflict_409_when_item_becomes_sold_before_payment(app, auth_client):
    assert auth_client.post("/api/cart/6").status_code == 201

    # Başka bir alıcı ürünü önce satın almış gibi simüle et
    conn = _connect(app.config["DATABASE"])
    conn.execute("UPDATE Listings SET Status = 'Sold' WHERE ListingId = 6")
    conn.commit()
    conn.close()

    res = auth_client.post(
        "/api/cart/checkout",
        json={
            "cardHolder": "Test Alıcı",
            "cardNumber": "4543600012345678",
            "expiry": "12/28",
            "cvv": "123",
            "shippingAddress": "Atatürk Cad. No:10 Ankara",
        },
    )
    assert res.status_code == 409
    assert 6 in res.get_json()["unavailableIds"]
