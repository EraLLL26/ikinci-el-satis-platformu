"""Flask API Fonksiyonel Testleri — Kategoriler, Arama/Filtreleme/Sıralama ve Favoriler."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.functional


def test_categories_endpoint_returns_seeded_categories(client):
    res = client.get("/api/categories")
    assert res.status_code == 200
    cats = res.get_json()["categories"]
    assert len(cats) == 7
    names = [c["name"] for c in cats]
    assert "Elektronik" in names
    elek = next(c for c in cats if c["name"] == "Elektronik")
    assert elek["listingCount"] == 3


def test_listings_default_sort_is_popular(client):
    res = client.get("/api/listings")
    assert res.status_code == 200
    data = res.get_json()
    assert data["total"] == 12
    fav_counts = [item["favoriteCount"] for item in data["items"]]
    assert fav_counts == sorted(fav_counts, reverse=True)
    # Girişsiz kullanıcı için tüm isFavorited değerleri False olmalı
    assert all(item["isFavorited"] is False for item in data["items"])


def test_listings_keyword_and_turkish_case_search(client):
    # Başlıkta arama
    r1 = client.get("/api/listings?q=iPhone")
    assert r1.status_code == 200
    assert r1.get_json()["total"] == 1
    assert "iPhone" in r1.get_json()["items"][0]["title"]

    # Açıklamada arama
    r2 = client.get("/api/listings?q=keten")
    assert r2.status_code == 200
    assert r2.get_json()["total"] == 1
    assert "koltuk" in r2.get_json()["items"][0]["title"].lower()

    # Şehir Türkçe küçük/büyük harf duyarsız arama (istanbul -> İstanbul)
    r3 = client.get("/api/listings?city=istanbul")
    assert r3.status_code == 200
    assert r3.get_json()["total"] >= 2
    assert all(i["city"] == "İstanbul" for i in r3.get_json()["items"])


def test_listings_category_price_condition_and_sort(client):
    r_cat = client.get("/api/listings?categoryId=1&sort=price_asc")
    assert r_cat.status_code == 200
    items = r_cat.get_json()["items"]
    assert len(items) == 3
    assert all(i["categoryName"] == "Elektronik" for i in items)
    prices = [i["price"] for i in items]
    assert prices == sorted(prices)

    r_price = client.get("/api/listings?minPrice=1000&maxPrice=5000&sort=price_desc")
    assert r_price.status_code == 200
    p_items = r_price.get_json()["items"]
    assert len(p_items) > 0
    assert all(1000 <= i["price"] <= 5000 for i in p_items)
    assert [i["price"] for i in p_items] == sorted([i["price"] for i in p_items], reverse=True)

    r_cond = client.get("/api/listings?city=Ankara&condition=LikeNew")
    assert r_cond.status_code == 200
    c_items = r_cond.get_json()["items"]
    assert len(c_items) == 3
    assert all(i["city"] == "Ankara" and i["condition"] == "LikeNew" for i in c_items)


def test_listings_pagination_and_detail(client):
    r_p1 = client.get("/api/listings?page=1&limit=5")
    r_p2 = client.get("/api/listings?page=2&limit=5")
    assert r_p1.status_code == 200
    assert r_p2.status_code == 200
    assert len(r_p1.get_json()["items"]) == 5
    assert r_p1.get_json()["totalPages"] == 3
    ids1 = {i["id"] for i in r_p1.get_json()["items"]}
    ids2 = {i["id"] for i in r_p2.get_json()["items"]}
    assert ids1.isdisjoint(ids2)

    first_id = r_p1.get_json()["items"][0]["id"]
    detail = client.get(f"/api/listings/{first_id}")
    assert detail.status_code == 200
    assert detail.get_json()["id"] == first_id
    assert "sellerName" in detail.get_json()


def test_listings_hides_sold_and_deleted_items(app, client):
    conn = _connect(app.config["DATABASE"])
    conn.execute("UPDATE Listings SET Status = 'Sold' WHERE ListingId = 1")
    conn.execute("UPDATE Listings SET Status = 'Deleted' WHERE ListingId = 2")
    conn.commit()
    conn.close()

    res = client.get("/api/listings")
    ids = {i["id"] for i in res.get_json()["items"]}
    assert 1 not in ids
    assert 2 not in ids
    assert client.get("/api/listings/1").status_code == 404


def test_favorites_lifecycle_add_idempotent_reorder_and_remove(auth_client):
    # Başlangıç favorilerini al
    r0 = auth_client.get("/api/favorites")
    assert r0.status_code == 200
    initial_ids = [i["id"] for i in r0.get_json()["items"]]
    assert len(initial_ids) == 3

    # Yeni bir ilanı favoriye ekle (id=2 başlangıçta demo kullanıcısında yok)
    r_add = auth_client.post("/api/favorites/2")
    assert r_add.status_code == 201
    assert r_add.get_json()["isFavorited"] is True
    cnt_after_add = r_add.get_json()["favoriteCount"]

    # Aynı ilanı tekrar ekle -> idempotent 200, sayı artmamalı
    r_dup = auth_client.post("/api/favorites/2")
    assert r_dup.status_code == 200
    assert r_dup.get_json()["favoriteCount"] == cnt_after_add

    # Sıralamayı değiştir: id=2'yi 1. sıraya taşı
    new_order = [2, *initial_ids]
    r_reord = auth_client.put("/api/favorites/reorder", json={"listingIds": new_order})
    assert r_reord.status_code == 200

    # Tekrar çek ve sıranın korunduğunu doğrula
    r_after = auth_client.get("/api/favorites?sort=custom")
    assert [i["id"] for i in r_after.get_json()["items"]] == new_order

    # Fiyata göre sıralama seçeneğini doğrula
    r_price = auth_client.get("/api/favorites?sort=price_asc")
    prices = [i["price"] for i in r_price.get_json()["items"]]
    assert prices == sorted(prices)

    # Favoriden çıkar
    r_del = auth_client.delete("/api/favorites/2")
    assert r_del.status_code == 200
    assert r_del.get_json()["isFavorited"] is False
    assert r_del.get_json()["favoriteCount"] == cnt_after_add - 1
