"""Admin Paneli Fonksiyonel Testleri — Kullanıcılar, Kategori Satış, Sohbet/Yasaklı Kelime, Şikayetler, Popüler Ürünler."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.functional


def test_admin_overview_and_user_management(admin_client):
    ov = admin_client.get("/api/admin/overview")
    assert ov.status_code == 200
    stats = ov.get_json()
    assert stats["totalUsers"] >= 5
    assert stats["openReports"] >= 2
    assert stats["flaggedMessages"] >= 1

    # Kullanıcı listesi & arama
    users_res = admin_client.get("/api/admin/users?q=Mehmet")
    assert users_res.status_code == 200
    users = users_res.get_json()["users"]
    assert len(users) == 1
    mehmet = users[0]

    # Kullanıcı düzenleme ve engelleme
    upd = admin_client.put(
        f"/api/admin/users/{mehmet['id']}",
        json={"city": "Bursa", "isBanned": True, "banReason": "Yasaklı kelime ihlali"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["user"]["isBanned"] is True
    assert upd.get_json()["user"]["city"] == "Bursa"

    # Engel kaldırma
    unban = admin_client.put(f"/api/admin/users/{mehmet['id']}", json={"isBanned": False})
    assert unban.status_code == 200
    assert unban.get_json()["user"]["isBanned"] is False

    # Admin kendi hesabını engelleyemez veya rolünü düşüremez
    me_id = admin_client.get("/api/users/me").get_json()["id"]
    assert admin_client.put(f"/api/admin/users/{me_id}", json={"isBanned": True}).status_code == 400
    assert admin_client.put(f"/api/admin/users/{me_id}", json={"role": "User"}).status_code == 400


def test_admin_category_sales_report_updates_after_checkout(auth_client, admin_client):
    before = admin_client.get("/api/admin/reports/category-sales").get_json()
    assert before["totalSold"] == 2
    assert before["totalRevenue"] == 4050.0

    # Normal kullanıcı Giyim kategorisinden 850 TL'lik ürünü satın alır
    assert auth_client.post("/api/cart/6").status_code == 201
    assert (
        auth_client.post(
            "/api/cart/checkout",
            json={
                "cardHolder": "Muhammed İkbal",
                "cardNumber": "4543600012345678",
                "expiry": "12/28",
                "cvv": "123",
                "shippingAddress": "Çankaya Bulvarı No:12 Ankara",
            },
        ).status_code
        == 201
    )

    after = admin_client.get("/api/admin/reports/category-sales").get_json()
    assert after["totalSold"] == 3
    assert after["totalRevenue"] == 4900.0
    giyim = next(c for c in after["categories"] if c["categoryName"] == "Giyim")
    assert giyim["soldCount"] == 1
    assert giyim["totalRevenue"] == 850.0


def test_admin_banned_words_and_conversation_scan(admin_client):
    # Başlangıç sohbetlerinde ihlalli mesaj tespit edilmeli
    convs = admin_client.get("/api/admin/conversations").get_json()["conversations"]
    assert len(convs) >= 2
    assert any(c["flaggedCount"] >= 1 for c in convs)

    # Yeni yasaklı kelime ekle ("faturası" temiz sohbette geçiyor)
    r_add = admin_client.post("/api/admin/banned-words", json={"word": "faturası"})
    assert r_add.status_code == 201
    word_id = r_add.get_json()["word"]["id"]

    # Aynı kelime tekrar eklenirse 409
    assert admin_client.post("/api/admin/banned-words", json={"word": "faturası"}).status_code == 409

    # Tarama sonucu artık daha fazla ihlalli mesaj görmeli
    scan = admin_client.post("/api/admin/conversations/scan").get_json()
    assert scan["flaggedCount"] >= 2

    # Kelimeyi sil ve tekrar kontrol et
    r_del = admin_client.delete(f"/api/admin/banned-words/{word_id}")
    assert r_del.status_code == 200
    assert r_del.get_json()["flaggedMessagesCount"] == 1


def test_admin_complaints_and_popular_listings(admin_client):
    complaints = admin_client.get("/api/admin/complaints").get_json()["complaints"]
    assert len(complaints) >= 2
    first_id = complaints[0]["reportId"]

    r_upd = admin_client.put(f"/api/admin/complaints/{first_id}", json={"status": "Reviewed"})
    assert r_upd.status_code == 200
    assert r_upd.get_json()["status"] == "Reviewed"

    # Geçersiz durum 400 dönmeli
    assert admin_client.put(f"/api/admin/complaints/{first_id}", json={"status": "Invalid"}).status_code == 400

    # Popüler ürünler favori sayısına göre azalan sırada olmalı
    pop = admin_client.get("/api/admin/popular-listings").get_json()["listings"]
    assert len(pop) > 0
    favs = [p["favoriteCount"] for p in pop]
    assert favs == sorted(favs, reverse=True)
