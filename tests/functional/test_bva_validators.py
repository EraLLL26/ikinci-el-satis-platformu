"""Sınır Değer Analizi (BVA) ve Eşdeğerlik Sınıfları (EP) Birim Testleri (Pytest)."""

from __future__ import annotations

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


@pytest.mark.parametrize(
    ("full_name", "expected_valid"),
    [
        ("", False),
        ("A", False),
        ("Al", True),
        ("a" * 100, True),
        ("a" * 101, False),
    ],
)
def test_register_fullname_boundaries(full_name: str, expected_valid: bool):
    errors = validate_register(
        {"fullName": full_name, "email": "test@example.com", "password": "Password1"}
    )
    assert ("fullName" not in errors) is expected_valid


@pytest.mark.parametrize(
    ("password", "expected_valid"),
    [
        ("Abc1234", False),          # 7 karakter (alt sınır dışı)
        ("Abc12345", True),          # 8 karakter (geçerli alt sınır)
        ("A1" + "a" * 62, True),     # 64 karakter (geçerli üst sınır)
        ("A1" + "a" * 63, False),    # 65 karakter (üst sınır dışı)
        ("abcdefgh", False),         # rakam yok
        ("12345678", False),         # harf yok
        ("A1" + "ş" * 40, False),    # >72 UTF-8 byte (bcrypt sınırı)
    ],
)
def test_register_password_boundaries(password: str, expected_valid: bool):
    errors = validate_register(
        {"fullName": "Muhammed İkbal", "email": "ikbal@example.com", "password": password}
    )
    assert ("password" not in errors) is expected_valid


def test_register_email_boundaries():
    base = {"fullName": "Test Kullanıcı", "password": "Password1"}
    assert "email" in validate_register({**base, "email": ""})
    assert "email" in validate_register({**base, "email": "gecersiz-eposta"})
    max_email = "a" * 138 + "@example.com"  # 150 karakter
    assert len(max_email) == 150
    assert "email" not in validate_register({**base, "email": max_email})
    assert "email" in validate_register({**base, "email": "a" + max_email})


def test_profile_and_password_change_boundaries():
    assert "phone" in validate_profile({"fullName": "Ali Veli", "phone": "053212345"})
    assert "phone" not in validate_profile({"fullName": "Ali Veli", "phone": "0532123456"})
    assert "city" in validate_profile({"fullName": "Ali Veli", "city": "a" * 61})
    assert "bio" in validate_profile({"fullName": "Ali Veli", "bio": "a" * 501})
    assert validate_profile({"fullName": "Ali Veli", "bio": "a" * 500}) == {}

    assert "currentPassword" in validate_password_change(
        {"currentPassword": "", "newPassword": "Password1"}
    )
    assert validate_password_change(
        {"currentPassword": "Old12345", "newPassword": "New12345"}
    ) == {}


def test_listing_query_defaults():
    errors, filters = validate_listing_query({})
    assert errors == {}
    assert filters["sort"] == "popular"
    assert filters["page"] == 1
    assert filters["limit"] == 24


@pytest.mark.parametrize(
    ("query", "error_field"),
    [
        ({"minPrice": "-0.01"}, "minPrice"),
        ({"maxPrice": "-1"}, "maxPrice"),
        ({"maxPrice": "10000000.01"}, "maxPrice"),
        ({"minPrice": "5000", "maxPrice": "4999"}, "minPrice"),
        ({"minPrice": "100abc"}, "minPrice"),
        ({"q": "a" * 101}, "q"),
        ({"city": "a" * 61}, "city"),
        ({"categoryId": "0"}, "categoryId"),
        ({"categoryId": "1 OR 1=1"}, "categoryId"),
        ({"condition": "Broken"}, "condition"),
        ({"sort": "price; DROP TABLE Listings"}, "sort"),
        ({"page": "0"}, "page"),
        ({"page": "1001"}, "page"),
        ({"limit": "0"}, "limit"),
        ({"limit": "49"}, "limit"),
    ],
)
def test_listing_query_invalid_boundaries(query: dict[str, str], error_field: str):
    errors, _ = validate_listing_query(query)
    assert error_field in errors


@pytest.mark.parametrize(
    "query",
    [
        {"minPrice": "0", "maxPrice": "0"},
        {"minPrice": "0.01", "maxPrice": "10000000"},
        {"minPrice": "5000", "maxPrice": "5000"},
        {"q": "a" * 100, "city": "a" * 60},
        {"categoryId": "1", "condition": "LikeNew", "sort": "price_asc"},
        {"page": "1", "limit": "1"},
        {"page": "1000", "limit": "48"},
    ],
)
def test_listing_query_valid_boundaries(query: dict[str, str]):
    errors, _ = validate_listing_query(query)
    assert errors == {}


def test_escape_like_special_chars():
    assert escape_like("100% _test_\\") == "100\\% \\_test\\_\\\\"


def test_favorite_order_boundaries():
    assert "listingIds" in validate_favorite_order({"listingIds": []})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": [1, 1]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": [0, 2]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": ["abc"]})[0]
    assert "listingIds" in validate_favorite_order({"listingIds": list(range(1, 202))})[0]

    errors, ids = validate_favorite_order({"listingIds": [11, 3, 5, 1]})
    assert errors == {}
    assert ids == [11, 3, 5, 1]
