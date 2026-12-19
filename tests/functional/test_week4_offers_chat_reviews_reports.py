"""Hafta 4 Fonksiyonel & BVA Testleri — Teklifler, Sohbet, Satıcı Puanlama ve Raporlama."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.functional


def test_offer_create_bva_and_seller_accept_reject(app, auth_client):
    # BVA: geçersiz teklifler -> 400
    for bad_price in (0, -50, 10_000_001):
        res = auth_client.post("/api/offers", json={"listingId": 1, "offeredPrice": bad_price})
        assert res.status_code == 400
        assert "offeredPrice" in res.get_json()["errors"]

    # Geçerli teklif -> 201
    create_res = auth_client.post("/api/offers", json={"listingId": 1, "offeredPrice": 11000})
    assert create_res.status_code == 201
    offer = create_res.get_json()["offer"]
    assert offer["status"] == "Pending"
    assert offer["offeredPrice"] == 11000.0

    # Gönderilen tekliflerde görünmeli
    sent = auth_client.get("/api/offers/sent").get_json()["offers"]
    assert any(o["offerId"] == offer["offerId"] for o in sent)

    # İlan sahibi (satici1) giriş yapıp teklifi kabul etsin
    seller_client = app.test_client()
    assert seller_client.post("/api/auth/login", json={"email": "satici1@ikinciel.test", "password": "Satici1234"}).status_code == 200
    received = seller_client.get("/api/offers/received").get_json()["offers"]
    assert any(o["offerId"] == offer["offerId"] for o in received)

    resp = seller_client.put(f"/api/offers/{offer['offerId']}/respond", json={"status": "Accepted"})
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "Accepted"

    # Aynı teklif tekrar yanıtlanamaz -> 409
    again = seller_client.put(f"/api/offers/{offer['offerId']}/respond", json={"status": "Rejected"})
    assert again.status_code == 409


def test_user_chat_messaging_and_banned_word_auto_flag(app, auth_client, admin_client):
    # İlan #2 (satici3'e ait) için sohbet başlat
    start_res = auth_client.post(
        "/api/conversations",
        json={"listingId": 2, "body": "Merhaba, bisikletin son fiyatı nedir?"},
    )
    assert start_res.status_code in (200, 201)
    conv_id = start_res.get_json()["conversation"]["conversationId"]

    # Yasaklı kelime içeren mesaj gönder -> otomatik IsFlagged=1 olmalı
    bad_msg = auth_client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"body": "Ödemeyi iban ile havale yapayım mı?"},
    )
    assert bad_msg.status_code == 201
    assert bad_msg.get_json()["item"]["isFlagged"] is True

    # Satıcı (satici3) sohbete yanıt versin
    seller_client = app.test_client()
    assert seller_client.post("/api/auth/login", json={"email": "satici3@ikinciel.test", "password": "Satici1234"}).status_code == 200
    reply = seller_client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"body": "Platform içi güvenli ödeme ile alabilirsiniz."},
    )
    assert reply.status_code == 201
    assert reply.get_json()["item"]["isFlagged"] is False

    # Admin sohbet listesinde yeni mesaj ve ihlal bayrağını görmeli
    admin_convs = admin_client.get("/api/admin/conversations").get_json()["conversations"]
    target = next(c for c in admin_convs if c["conversationId"] == conv_id)
    assert target["flaggedCount"] >= 1


def test_seller_profile_rating_and_user_report(app, auth_client, admin_client):
    # demo kullanıcısı seed.py'deki siparişinden dolayı satici1'i puanlayabilmeli
    conn = _connect(app.config["DATABASE"])
    s1_id = conn.execute("SELECT UserId FROM Users WHERE Email = 'satici1@ikinciel.test'").fetchone()["UserId"]
    conn.close()

    prof = auth_client.get(f"/api/sellers/{s1_id}")
    assert prof.status_code == 200
    data = prof.get_json()
    assert data["seller"]["fullName"] == "Ayşe Yılmaz"
    assert len(data["ratableOrderItems"]) >= 1
    oi_id = data["ratableOrderItems"][0]["orderItemId"]

    # BVA: geçersiz puan (0 ve 6) -> 400
    assert auth_client.post(f"/api/sellers/{s1_id}/reviews", json={"orderItemId": oi_id, "rating": 0}).status_code == 400
    assert auth_client.post(f"/api/sellers/{s1_id}/reviews", json={"orderItemId": oi_id, "rating": 6}).status_code == 400

    # Geçerli puan -> 201
    rev = auth_client.post(
        f"/api/sellers/{s1_id}/reviews",
        json={"orderItemId": oi_id, "rating": 5, "comment": "Hızlı kargo ve temiz ürün."},
    )
    assert rev.status_code == 201
    assert rev.get_json()["avgRating"] == 5.0

    # Aynı sipariş kalemine ikinci puan -> 409
    dup = auth_client.post(
        f"/api/sellers/{s1_id}/reviews",
        json={"orderItemId": oi_id, "rating": 4},
    )
    assert dup.status_code == 409

    # Raporlama: kısa açıklama -> 400, geçerli -> 201
    assert auth_client.post("/api/reports", json={"reportedListingId": 1, "reason": "Kısa"}).status_code == 400
    rep = auth_client.post(
        "/api/reports",
        json={"reportedListingId": 1, "reason": "İlan açıklamasında eksik teknik bilgi bulunuyor."},
    )
    assert rep.status_code == 201
    report_id = rep.get_json()["reportId"]

    # Admin şikayet listesinde görünmeli
    complaints = admin_client.get("/api/admin/complaints").get_json()["complaints"]
    assert any(c["reportId"] == report_id for c in complaints)
