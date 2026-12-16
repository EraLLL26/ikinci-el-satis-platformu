"""Sepet, Simüle Ödeme ve Sipariş Geçmişi Fonksiyonel + BVA Testleri (Pytest)."""

from __future__ import annotations

import pytest

from backend.flask_app.validators import validate_checkout

pytestmark = pytest.mark.functional

VALID_CHECKOUT = {
    "cardHolder": "Muhammed İkbal Acar",
    "cardNumber": "4543 6000 1234 5678",
    "expiry": "12/28",
    "cvv": "123",
    "shippingAddress": "Çankaya Mah. Atatürk Bulvarı No:45 Ankara",
    "simulateResult": "success",
}


@pytest.mark.parametrize(
    ("override", "expected_error_field"),
    [
        ({"cardHolder": "A"}, "cardHolder"),
        ({"cardHolder": "a" * 101}, "cardHolder"),
        ({"cardNumber": "454360001234567"}, "cardNumber"),     # 15 hane
        ({"cardNumber": "45436000123456789"}, "cardNumber"),   # 17 hane
        ({"cardNumber": "4543abcd12345678"}, "cardNumber"),    # harf içeriyor
        ({"expiry": "00/28"}, "expiry"),
        ({"expiry": "13/28"}, "expiry"),
        ({"expiry": "2028/12"}, "expiry"),
        ({"cvv": "12"}, "cvv"),
        ({"cvv": "12345"}, "cvv"),
        ({"shippingAddress": "Kısa adr"}, "shippingAddress"),  # 8 karakter
        ({"shippingAddress": "a" * 301}, "shippingAddress"),
        ({"simulateResult": "hack"}, "simulateResult"),
    ],
)
def test_checkout_bva_invalid_inputs(override: dict[str, str], expected_error_field: str):
    payload = {**VALID_CHECKOUT, **override}
    errors, _ = validate_checkout(payload)
    assert expected_error_field in errors


def test_checkout_bva_valid_boundaries():
    errors, cleaned = validate_checkout(
        {
            "cardHolder": "Al",
            "cardNumber": "1234567812345678",
            "expiry": "01/29",
            "cvv": "1234",
            "shippingAddress": "a" * 10,
            "simulateResult": "fail",
        }
    )
    assert errors == {}
    assert cleaned["cardLast4"] == "5678"
    assert cleaned["simulateResult"] == "fail"


def test_cart_add_idempotent_remove_and_clear(auth_client):
    r_add = auth_client.post("/api/cart/1")
    assert r_add.status_code == 201
    assert r_add.get_json()["cartCount"] == 1

    # İkinci el: aynı ilan tekrar eklenirse mükerrer satır açılmaz (200)
    r_dup = auth_client.post("/api/cart/1")
    assert r_dup.status_code == 200
    assert r_dup.get_json()["cartCount"] == 1

    auth_client.post("/api/cart/2")
    r_cart = auth_client.get("/api/cart")
    assert r_cart.status_code == 200
    cart_data = r_cart.get_json()
    assert cart_data["itemCount"] == 2
    assert cart_data["totalAmount"] == 12500.0 + 2750.0

    # Tekil çıkarma
    r_del = auth_client.delete("/api/cart/1")
    assert r_del.status_code == 200
    assert r_del.get_json()["cartCount"] == 1

    # Sepeti tamamen temizleme
    r_clear = auth_client.delete("/api/cart")
    assert r_clear.status_code == 200
    assert r_clear.get_json()["cartCount"] == 0


def test_seller_cannot_add_own_listing_to_cart(app):
    c = app.test_client()
    assert c.post("/api/auth/login", json={"email": "satici1@ikinciel.test", "password": "Satici1234"}).status_code == 200
    # İlan 1 satici1'e ait
    res = c.post("/api/cart/1")
    assert res.status_code == 400
    assert "Kendi ilanınızı" in res.get_json()["message"]


def test_empty_cart_checkout_returns_400(auth_client):
    res = auth_client.post("/api/cart/checkout", json=VALID_CHECKOUT)
    assert res.status_code == 400
    assert "boş" in res.get_json()["message"].lower()


def test_simulated_checkout_failure_keeps_cart_and_active_listings(auth_client):
    assert auth_client.post("/api/cart/6").status_code == 201
    res = auth_client.post("/api/cart/checkout", json={**VALID_CHECKOUT, "simulateResult": "fail"})
    assert res.status_code == 402
    assert res.get_json()["paymentStatus"] == "Failed"

    # Sepet boşalmamalı ve ilan hâlâ aktif olmalı
    assert auth_client.get("/api/cart").get_json()["itemCount"] == 1
    assert auth_client.get("/api/listings/6").status_code == 200


def test_simulated_checkout_success_marks_sold_and_ignores_client_total(auth_client):
    assert auth_client.post("/api/cart/6").status_code == 201  # 850 TL (Giyim)
    assert auth_client.post("/api/cart/8").status_code == 201  # 1900 TL (Ev & Yaşam)

    # İstemci sahte totalAmount gönderse bile sunucu DB fiyatını hesaplamalı
    res = auth_client.post(
        "/api/cart/checkout",
        json={**VALID_CHECKOUT, "totalAmount": 1.0},
    )
    assert res.status_code == 201
    body = res.get_json()
    assert body["paymentStatus"] == "Paid"
    assert body["totalAmount"] == 2750.0
    assert len(body["items"]) == 2

    # Sepet boşalmış olmalı, satılan ilanlar artık aktif listelemede görünmemeli
    assert auth_client.get("/api/cart").get_json()["itemCount"] == 0
    assert auth_client.get("/api/listings/6").status_code == 404
    assert auth_client.get("/api/listings/8").status_code == 404

    # Sipariş geçmişinde görünmeli
    orders = auth_client.get("/api/orders").get_json()["orders"]
    assert any(o["orderId"] == body["orderId"] and o["paymentStatus"] == "Paid" for o in orders)
