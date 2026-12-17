# Sinir Deger Analizi (BVA) birim testleri - kayit, profil, arama ve favoriler
import pytest
from backend.flask_app.validators import (
    escape_like,
    validate_favorite_order,
    validate_listing_query,
    validate_password_change,
    validate_profile,
    validate_register,
)

pytestmark = pytest.mark.functional


def test_kayit_ad_soyad_sinirlari():
    temel = {"email": "test@example.com", "password": "Password1"}

    # 0 ve 1 karakter reddedilmeli
    assert "fullName" in validate_register({**temel, "fullName": ""})
    assert "fullName" in validate_register({**temel, "fullName": "A"})

    # 2 ve 100 karakter kabul edilmeli
    assert "fullName" not in validate_register({**temel, "fullName": "Al"})
    assert "fullName" not in validate_register({**temel, "fullName": "a" * 100})

    # 101 karakter reddedilmeli
    assert "fullName" in validate_register({**temel, "fullName": "a" * 101})


def test_kayit_sifre_sinirlari():
    temel = {"fullName": "Muhammed İkbal", "email": "ikbal@example.com"}

    assert "password" in validate_register({**temel, "password": "Abc1234"})          # 7 karakter
    assert "password" not in validate_register({**temel, "password": "Abc12345"})     # 8 karakter (gecerli)
    assert "password" not in validate_register({**temel, "password": "A1" + "a" * 62})  # 64 karakter (gecerli)
    assert "password" in validate_register({**temel, "password": "A1" + "a" * 63})    # 65 karakter
    assert "password" in validate_register({**temel, "password": "abcdefgh"})         # rakam yok
    assert "password" in validate_register({**temel, "password": "12345678"})         # harf yok
    assert "password" in validate_register({**temel, "password": "A1" + "ş" * 40})    # 72 byte ustu


def test_kayit_eposta_ve_profil_sinirlari():
    temel = {"fullName": "Test Kullanıcı", "password": "Password1"}
    assert "email" in validate_register({**temel, "email": ""})
    assert "email" in validate_register({**temel, "email": "gecersiz-eposta"})

    max_email = "a" * 138 + "@example.com"  # tam 150 karakter
    assert "email" not in validate_register({**temel, "email": max_email})
    assert "email" in validate_register({**temel, "email": "a" + max_email})

    # Profil telefon, sehir ve hakkimda sinirlari
    assert "phone" in validate_profile({"fullName": "Ali Veli", "phone": "053212345"})
    assert "phone" not in validate_profile({"fullName": "Ali Veli", "phone": "0532123456"})
    assert "city" in validate_profile({"fullName": "Ali Veli", "city": "a" * 61})
    assert "bio" in validate_profile({"fullName": "Ali Veli", "bio": "a" * 501})
    assert validate_profile({"fullName": "Ali Veli", "bio": "a" * 500}) == {}

    # Sifre degistirme kontrolu
    assert "currentPassword" in validate_password_change({"currentPassword": "", "newPassword": "Password1"})
    assert validate_password_change({"currentPassword": "Old12345", "newPassword": "New12345"}) == {}


def test_arama_ve_fiyat_filtre_sinirlari():
    # Bos sorgu varsayilanlarla gecmeli
    errors, filters = validate_listing_query({})
    assert errors == {}
    assert filters["sort"] == "popular"
    assert filters["page"] == 1

    # Gecerli fiyat sinirlari
    assert validate_listing_query({"minPrice": "0", "maxPrice": "0"})[0] == {}
    assert validate_listing_query({"minPrice": "0.01", "maxPrice": "10000000"})[0] == {}
    assert validate_listing_query({"minPrice": "5000", "maxPrice": "5000"})[0] == {}

    # Gecersiz fiyat sinirlari
    assert "minPrice" in validate_listing_query({"minPrice": "-0.01"})[0]
    assert "maxPrice" in validate_listing_query({"maxPrice": "10000000.01"})[0]
    assert "minPrice" in validate_listing_query({"minPrice": "5000", "maxPrice": "4999"})[0]
    assert "minPrice" in validate_listing_query({"minPrice": "100abc"})[0]


def test_arama_metin_kategori_siralama_ve_sayfalama_sinirlari():
    assert validate_listing_query({"q": "a" * 100, "city": "a" * 60})[0] == {}
    assert "q" in validate_listing_query({"q": "a" * 101})[0]
    assert "city" in validate_listing_query({"city": "a" * 61})[0]

    assert "categoryId" in validate_listing_query({"categoryId": "0"})[0]
    assert "categoryId" in validate_listing_query({"categoryId": "1 OR 1=1"})[0]
    assert "condition" in validate_listing_query({"condition": "Broken"})[0]
    assert "sort" in validate_listing_query({"sort": "price; DROP TABLE Listings"})[0]

    assert validate_listing_query({"page": "1", "limit": "1"})[0] == {}
    assert validate_listing_query({"page": "1000", "limit": "48"})[0] == {}
    assert "page" in validate_listing_query({"page": "0"})[0]
    assert "page" in validate_listing_query({"page": "1001"})[0]
    assert "limit" in validate_listing_query({"limit": "49"})[0]

    assert escape_like("100% _test_\\") == "100\\% \\_test\\_\\\\"


def test_favori_siralama_sinirlari():
    assert "listingIds" in validate_favorite_order({"listingIds": []})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": [1, 1]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": [0, 2]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": ["abc"]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": list(range(1, 202))})[0]

    errors, ids = validate_favorite_order({"listingIds": [11, 3, 5, 1]})
    assert errors == {}
    assert ids == [11, 3, 5, 1]
