"""Güvenlik Testleri — İlan CRUD Yetkilendirme (401), IDOR (403) ve XSS URL Engeli."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.security


def test_unauthenticated_listing_crud_returns_401(client):
    assert client.get("/api/listings/mine").status_code == 401
    assert client.post("/api/listings", json={"title": "Test İlan"}).status_code == 401
    assert client.put("/api/listings/1", json={"title": "Test İlan"}).status_code == 401
    assert client.delete("/api/listings/1").status_code == 401


def test_idor_cannot_edit_or_delete_another_users_listing_returns_403(auth_client):
    # İlan #1 satici1'e ait, demo kullanıcısı düzenleyemez veya silemez
    upd = auth_client.put(
        "/api/listings/1",
        json={
            "title": "Başkasının İlanını Değiştir",
            "description": "Yetkisiz düzenleme denemesi açıklaması.",
            "categoryId": 1,
            "price": 100,
            "condition": "Good",
        },
    )
    assert upd.status_code == 403

    delete_res = auth_client.delete("/api/listings/1")
    assert delete_res.status_code == 403


def test_rejects_javascript_scheme_in_image_url(auth_client):
    res = auth_client.post(
        "/api/listings",
        json={
            "title": "XSS Görsel Test İlanı",
            "description": "Zararlı javascript URL şeması engellenmelidir.",
            "categoryId": 1,
            "price": 500,
            "condition": "Good",
            "imageUrl": "javascript:alert(1)",
        },
    )
    assert res.status_code == 400
    assert "imageUrl" in res.get_json()["errors"]
