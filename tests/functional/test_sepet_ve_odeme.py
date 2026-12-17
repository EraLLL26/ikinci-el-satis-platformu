# Sepet ve simule odeme fonksiyonel + BVA testleri
import pytest
from backend.flask_app.validators import validate_checkout

pytestmark = pytest.mark.functional

GECERLI_ODEME = {
    "cardHolder": "Muhammed İkbal Acar",
    "cardNumber": "4543 6000 1234 5678",
    "expiry": "12/28",
    "cvv": "123",
    "shippingAddress": "Çankaya Mah. Atatürk Bulvarı No:45 Ankara",
    "simulateResult": "success",
}


def test_odeme_formu_sinir_degerleri():
    # Gecerli alt sinirlar
    errors, cleaned = validate_checkout({
        "cardHolder": "Al",
        "cardNumber": "1234567812345678",
        "expiry": "01/29",
        "cvv": "1234",
        "shippingAddress": "a" * 10,
        "simulateResult": "fail",
    })
    assert errors == {}
    assert cleaned["cardLast4"] == "5678"

    # Gecersiz sinirlar
    assert "cardHolder" in validate_checkout({**GECERLI_ODEME, "cardHolder": "A"})[0]
    assert "cardNumber" in validate_checkout({**GECERLI_ODEME, "cardNumber": "454360001234567"})[0]
    assert "cardNumber" in validate_checkout({**GECERLI_ODEME, "cardNumber": "4543abcd12345678"})[0]
    assert "expiry" in validate_checkout({**GECERLI_ODEME, "expiry": "13/28"})[0]
    assert "cvv" in validate_checkout({**GECERLI_ODEME, "cvv": "12"})[0]
    assert "shippingAddress" in validate_checkout({**GECERLI_ODEME, "shippingAddress": "Kısa"})[0]
    assert "simulateResult" in validate_checkout({**GECERLI_ODEME, "simulateResult": "hack"})[0]


def test_sepete_ekle_cikar_ve_temizle(auth_client):
    assert auth_client.post("/api/cart/1").status_code == 201
    # Ayni ilan tekrar eklenirse ikinci kez eklenmez (200)
    assert auth_client.post("/api/cart/1").status_code == 200

    auth_client.post("/api/cart/2")
    sepet = auth_client.get("/api/cart").get_json()
    assert sepet["itemCount"] == 2
    assert sepet["totalAmount"] == 12500.0 + 2750.0

    assert auth_client.delete("/api/cart/1").get_json()["cartCount"] == 1
    assert auth_client.delete("/api/cart").get_json()["cartCount"] == 0


def test_kendi_ilanini_sepete_ekleyemez(app):
    c = app.test_client()
    c.post("/api/auth/login", json={"email": "satici1@ikinciel.test", "password": "Satici1234"})
    res = c.post("/api/cart/1")
    assert res.status_code == 400


def test_bos_sepet_ve_basarisiz_odeme_simulasyonu(auth_client):
    # Bos sepette odeme yapilamaz
    assert auth_client.post("/api/cart/checkout", json=GECERLI_ODEME).status_code == 400

    # Basarisiz odemede sepet bosalmamali ve ilan aktif kalmali
    auth_client.post("/api/cart/6")
    res = auth_client.post("/api/cart/checkout", json={**GECERLI_ODEME, "simulateResult": "fail"})
    assert res.status_code == 402
    assert auth_client.get("/api/cart").get_json()["itemCount"] == 1
    assert auth_client.get("/api/listings/6").status_code == 200


def test_basarili_odeme_ilanlari_satildi_yapar(auth_client):
    auth_client.post("/api/cart/6")  # 850 TL
    auth_client.post("/api/cart/8")  # 1900 TL

    # Kullanici sahte toplam gonderse bile sunucu gercek fiyati hesaplamali
    res = auth_client.post("/api/cart/checkout", json={**GECERLI_ODEME, "totalAmount": 1.0})
    assert res.status_code == 201
    data = res.get_json()
    assert data["totalAmount"] == 2750.0
    assert data["paymentStatus"] == "Paid"

    # Sepet bosalmali ve satilan ilanlar listeden kalkmali
    assert auth_client.get("/api/cart").get_json()["itemCount"] == 0
    assert auth_client.get("/api/listings/6").status_code == 404
    assert auth_client.get("/api/listings/8").status_code == 404

    orders = auth_client.get("/api/orders").get_json()["orders"]
    assert any(o["orderId"] == data["orderId"] for o in orders)
