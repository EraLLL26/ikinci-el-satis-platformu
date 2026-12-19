"""Hafta 4 Güvenlik Testleri — Teklif/Sohbet/Puanlama/Rapor 401, IDOR 403 ve Kendine İşlem Engeli."""

from __future__ import annotations

import pytest

from backend.flask_app.db import _connect

pytestmark = pytest.mark.security


def test_unauthenticated_week4_endpoints_return_401(client):
    assert client.get("/api/offers/sent").status_code == 401
    assert client.get("/api/offers/received").status_code == 401
    assert client.post("/api/offers", json={"listingId": 1, "offeredPrice": 100}).status_code == 401
    assert client.put("/api/offers/1/respond", json={"status": "Accepted"}).status_code == 401
    assert client.get("/api/conversations").status_code == 401
    assert client.post("/api/conversations", json={"listingId": 1}).status_code == 401
    assert client.get("/api/conversations/1/messages").status_code == 401
    assert client.post("/api/conversations/1/messages", json={"body": "selam"}).status_code == 401
    assert client.post("/api/sellers/1/reviews", json={"orderItemId": 1, "rating": 5}).status_code == 401
    assert client.post("/api/reports", json={"reportedListingId": 1, "reason": "Geçerli şikayet nedeni."}).status_code == 401


def test_idor_offer_response_and_chat_access_blocked_with_403(app, auth_client):
    # demo kullanıcısı ilan #1'e teklif versin (ilan #1 satici1'e ait)
    offer_id = auth_client.post("/api/offers", json={"listingId": 1, "offeredPrice": 9000}).get_json()["offer"]["offerId"]

    # satici2 (ilan sahibi değil) teklifi yanıtlayamamalı -> 403
    s2 = app.test_client()
    assert s2.post("/api/auth/login", json={"email": "satici2@ikinciel.test", "password": "Satici1234"}).status_code == 200
    assert s2.put(f"/api/offers/{offer_id}/respond", json={"status": "Accepted"}).status_code == 403

    # demo kullanıcısının satici1 ile olan sohbetini satici2 okuyamamalı ve yazamamalı -> 403
    conv_id = auth_client.post("/api/conversations", json={"listingId": 1, "body": "Merhaba"}).get_json()["conversation"]["conversationId"]
    assert s2.get(f"/api/conversations/{conv_id}/messages").status_code == 403
    assert s2.post(f"/api/conversations/{conv_id}/messages", json={"body": "Sızma denemesi"}).status_code == 403


def test_cannot_review_without_purchase_or_review_self(app, auth_client):
    conn = _connect(app.config["DATABASE"])
    s3_id = conn.execute("SELECT UserId FROM Users WHERE Email = 'satici3@ikinciel.test'").fetchone()["UserId"]
    demo_id = conn.execute("SELECT UserId FROM Users WHERE Email = 'demo@ikinciel.test'").fetchone()["UserId"]
    oi_id = conn.execute("SELECT OrderItemId FROM OrderItems LIMIT 1").fetchone()["OrderItemId"]
    conn.close()

    # Kendine puan verme -> 400
    assert auth_client.post(f"/api/sellers/{demo_id}/reviews", json={"orderItemId": oi_id, "rating": 5}).status_code == 400

    # satici3'ten satın alma yok, satici1'in OrderItemId'si ile satici3'e puan verilmemeli -> 403
    assert auth_client.post(f"/api/sellers/{s3_id}/reviews", json={"orderItemId": oi_id, "rating": 1}).status_code == 403
