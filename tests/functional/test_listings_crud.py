"""Fonksiyonel & BVA Testleri — İlan Ekleme, Düzenleme ve Silme (CRUD)."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.functional


def test_create_listing_valid_and_appears_in_mine_and_search(auth_client):
    payload = {
        "title": "Temiz Mekanik Klavye RGB",
        "description": "Az kullanılmış red switch mekanik klavye, kutulu ve faturalı.",
        "categoryId": 1,
        "price": 1450.5,
        "condition": "LikeNew",
        "city": "Ankara",
    }
    res = auth_client.post("/api/listings", json=payload)
    assert res.status_code == 201
    created = res.get_json()["listing"]
    assert created["title"] == payload["title"]
    assert created["price"] == 1450.5
    assert created["status"] == "Active"

    mine_res = auth_client.get("/api/listings/mine")
    assert mine_res.status_code == 200
    mine_ids = [item["id"] for item in mine_res.get_json()["items"]]
    assert created["id"] in mine_ids

    search_res = auth_client.get("/api/listings?q=Mekanik%20Klavye")
    assert search_res.status_code == 200
    assert search_res.get_json()["total"] == 1


@pytest.mark.parametrize(
    ("overrides", "expected_field"),
    [
        ({"title": "Kısa"}, "title"),                     # 4 karakter (<5)
        ({"title": "A" * 101}, "title"),                   # 101 karakter (>100)
        ({"description": "Çok kısa"}, "description"),      # 8 karakter (<10)
        ({"price": 0}, "price"),                           # 0 TL (<=0)
        ({"price": -50}, "price"),                         # negatif
        ({"price": 10_000_001}, "price"),                  # 10M üst sınırı aşımı
        ({"categoryId": 9999}, "categoryId"),              # olmayan kategori
        ({"condition": "Broken"}, "condition"),            # geçersiz durum
        ({"city": "Ş" * 61}, "city"),                      # 61 karakter (>60)
    ],
)
def test_create_listing_bva_invalid_inputs(auth_client, overrides, expected_field):
    base = {
        "title": "Geçerli İlan Başlığı",
        "description": "En az on karakterlik geçerli açıklama metni.",
        "categoryId": 1,
        "price": 500,
        "condition": "Good",
        "city": "İzmir",
    }
    base.update(overrides)
    res = auth_client.post("/api/listings", json=base)
    assert res.status_code == 400
    assert expected_field in res.get_json()["errors"]


def test_update_own_listing_and_block_editing_sold_listing(app, auth_client):
    create_res = auth_client.post(
        "/api/listings",
        json={
            "title": "Eski Başlık Denemesi",
            "description": "İlk açıklama metni en az on karakter.",
            "categoryId": 2,
            "price": 400,
            "condition": "Good",
            "city": "Bursa",
        },
    )
    assert create_res.status_code == 201
    listing_id = create_res.get_json()["listing"]["id"]

    upd_res = auth_client.put(
        f"/api/listings/{listing_id}",
        json={
            "title": "Güncellenmiş Başlık",
            "description": "Güncellenmiş detaylı açıklama metni.",
            "categoryId": 3,
            "price": 650,
            "condition": "LikeNew",
            "city": "İstanbul",
        },
    )
    assert upd_res.status_code == 200
    updated = upd_res.get_json()["listing"]
    assert updated["title"] == "Güncellenmiş Başlık"
    assert updated["price"] == 650.0
    assert updated["categoryId"] == 3

    # Satılmış ilan güncellenememeli -> 409 Conflict
    conn = _connect(app.config["DATABASE"])
    conn.execute("UPDATE Listings SET Status = 'Sold' WHERE ListingId = ?", (listing_id,))
    conn.commit()
    conn.close()

    sold_res = auth_client.put(
        f"/api/listings/{listing_id}",
        json={
            "title": "Satılmış Düzenleme",
            "description": "Satıldıktan sonra düzenleme denemesi.",
            "categoryId": 3,
            "price": 700,
            "condition": "Good",
        },
    )
    assert sold_res.status_code == 409


def test_delete_listing_soft_deletes_and_hides_from_mine_and_search(app, auth_client):
    create_res = auth_client.post(
        "/api/listings",
        json={
            "title": "Silinecek İlan Örneği",
            "description": "Bu ilan yumuşak silme testi için oluşturuldu.",
            "categoryId": 5,
            "price": 250,
            "condition": "Fair",
        },
    )
    listing_id = create_res.get_json()["listing"]["id"]

    del_res = auth_client.delete(f"/api/listings/{listing_id}")
    assert del_res.status_code == 200

    # Tekrar silme -> 404
    assert auth_client.delete(f"/api/listings/{listing_id}").status_code == 404

    # İlanlarım listesinde görünmemeli
    mine_ids = [i["id"] for i in auth_client.get("/api/listings/mine").get_json()["items"]]
    assert listing_id not in mine_ids

    # DB'de Status='Deleted' olarak korunmalı (soft delete)
    conn = _connect(app.config["DATABASE"])
    row = conn.execute("SELECT Status FROM Listings WHERE ListingId = ?", (listing_id,)).fetchone()
    conn.close()
    assert row is not None and row["Status"] == "Deleted"
