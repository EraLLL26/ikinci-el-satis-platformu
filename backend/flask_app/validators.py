"""Doğrulama kuralları — Kayıt/Giriş/Profil ve Arama/Filtreleme/Favoriler sınır değer kuralları."""

from __future__ import annotations

import math
import re
from typing import Any

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_RE = re.compile(r"^[0-9+\s()-]{10,20}$")
INT_RE = re.compile(r"^\d+$")
PRICE_RE = re.compile(r"^-?\d+(\.\d{1,2})?$")

AUTH_RULES = {
    "fullName": {"min": 2, "max": 100},
    "email": {"max": 150},
    "password": {"min": 8, "max": 64, "max_bytes": 72},
    "phone": {"min": 10, "max": 20},
    "city": {"max": 60},
    "bio": {"max": 500},
}

SEARCH_RULES = {
    "q": {"max": 100},
    "city": {"max": 60},
    "price": {"min": 0.0, "max": 10_000_000.0},
    "page": {"min": 1, "max": 1000, "default": 1},
    "limit": {"min": 1, "max": 48, "default": 24},
    "reorderMax": 200,
}

ALLOWED_CONDITIONS = ("New", "LikeNew", "Good", "Fair")
ALLOWED_SORTS = ("popular", "newest", "price_asc", "price_desc")
ALLOWED_FAV_SORTS = ("custom", "popular", "newest", "price_asc", "price_desc")


def clean_str(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _check_full_name(value: Any, errors: dict[str, str]) -> None:
    s = clean_str(value)
    if len(s) < AUTH_RULES["fullName"]["min"] or len(s) > AUTH_RULES["fullName"]["max"]:
        errors["fullName"] = (
            f"Ad soyad {AUTH_RULES['fullName']['min']}-{AUTH_RULES['fullName']['max']} karakter olmalıdır."
        )


def _check_password(value: Any, errors: dict[str, str], field: str = "password") -> None:
    if (
        not isinstance(value, str)
        or len(value) < AUTH_RULES["password"]["min"]
        or len(value) > AUTH_RULES["password"]["max"]
    ):
        errors[field] = (
            f"Şifre {AUTH_RULES['password']['min']}-{AUTH_RULES['password']['max']} karakter olmalıdır."
        )
    elif not re.search(r"[A-Za-z]", value) or not re.search(r"[0-9]", value):
        errors[field] = "Şifre en az bir harf ve bir rakam içermelidir."
    elif len(value.encode("utf-8")) > AUTH_RULES["password"]["max_bytes"]:
        errors[field] = "Şifre çok uzun (bcrypt sınırı)."


def validate_register(body: dict[str, Any] | None) -> dict[str, str]:
    data = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}
    _check_full_name(data.get("fullName"), errors)
    email = clean_str(data.get("email")).lower()
    if not email:
        errors["email"] = "E-posta zorunludur."
    elif len(email) > AUTH_RULES["email"]["max"] or not EMAIL_RE.match(email):
        errors["email"] = "Geçerli bir e-posta giriniz."
    _check_password(data.get("password"), errors)
    return errors


def validate_profile(body: dict[str, Any] | None) -> dict[str, str]:
    data = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}
    _check_full_name(data.get("fullName"), errors)
    phone = clean_str(data.get("phone"))
    if phone and not PHONE_RE.match(phone):
        errors["phone"] = "Telefon 10-20 karakter olmalı ve yalnızca rakam, +, (, ), - içerebilir."
    if len(clean_str(data.get("city"))) > AUTH_RULES["city"]["max"]:
        errors["city"] = f"Şehir en fazla {AUTH_RULES['city']['max']} karakter olabilir."
    if len(clean_str(data.get("bio"))) > AUTH_RULES["bio"]["max"]:
        errors["bio"] = f"Hakkımda en fazla {AUTH_RULES['bio']['max']} karakter olabilir."
    return errors


def validate_password_change(body: dict[str, Any] | None) -> dict[str, str]:
    data = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}
    current_pw = data.get("currentPassword")
    if not isinstance(current_pw, str) or not current_pw:
        errors["currentPassword"] = "Mevcut şifre zorunludur."
    _check_password(data.get("newPassword"), errors, field="newPassword")
    return errors


def parse_positive_int(value: Any) -> int | None:
    """Pozitif tam sayı döndürür; boşsa None; geçersizse ValueError fırlatır."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Geçersiz tam sayı")
    raw = str(value) if isinstance(value, int) else clean_str(value)
    if not INT_RE.match(raw):
        raise ValueError("Geçersiz tam sayı")
    num = int(raw)
    if num <= 0:
        raise ValueError("Pozitif tam sayı olmalı")
    return num


def parse_price(value: Any) -> float | None:
    """En fazla 2 ondalıklı sayı döndürür; boşsa None; geçersizse ValueError fırlatır."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Geçersiz fiyat")
    raw = str(value) if isinstance(value, (int, float)) else clean_str(value).replace(",", ".")
    if not PRICE_RE.match(raw):
        raise ValueError("Geçersiz fiyat formatı")
    num = float(raw)
    if not math.isfinite(num):
        raise ValueError("Sonlu fiyat olmalı")
    return num


def escape_like(value: str) -> str:
    """SQL LIKE desenindeki özel karakterleri (\\, %, _) güvenli biçimde kaçırır."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def validate_listing_query(query: dict[str, Any] | None) -> tuple[dict[str, str], dict[str, Any]]:
    params = query if query is not None else {}
    errors: dict[str, str] = {}
    filters: dict[str, Any] = {
        "q": "",
        "categoryId": None,
        "minPrice": None,
        "maxPrice": None,
        "city": "",
        "condition": "",
        "sort": "popular",
        "page": SEARCH_RULES["page"]["default"],
        "limit": SEARCH_RULES["limit"]["default"],
    }

    if "q" in params and params.get("q") is not None:
        q = clean_str(params.get("q"))
        if len(q) > SEARCH_RULES["q"]["max"]:
            errors["q"] = f"Arama metni en fazla {SEARCH_RULES['q']['max']} karakter olabilir."
        else:
            filters["q"] = q

    if params.get("categoryId") not in (None, ""):
        try:
            filters["categoryId"] = parse_positive_int(params.get("categoryId"))
        except ValueError:
            errors["categoryId"] = "Geçerli bir kategori seçiniz."

    if params.get("minPrice") not in (None, ""):
        try:
            min_p = parse_price(params.get("minPrice"))
            if min_p is None or min_p < SEARCH_RULES["price"]["min"] or min_p > SEARCH_RULES["price"]["max"]:
                raise ValueError()
            filters["minPrice"] = min_p
        except ValueError:
            errors["minPrice"] = "Minimum fiyat 0 ile 10.000.000 arasında olmalıdır."

    if params.get("maxPrice") not in (None, ""):
        try:
            max_p = parse_price(params.get("maxPrice"))
            if max_p is None or max_p < SEARCH_RULES["price"]["min"] or max_p > SEARCH_RULES["price"]["max"]:
                raise ValueError()
            filters["maxPrice"] = max_p
        except ValueError:
            errors["maxPrice"] = "Maksimum fiyat 0 ile 10.000.000 arasında olmalıdır."

    if (
        filters["minPrice"] is not None
        and filters["maxPrice"] is not None
        and filters["minPrice"] > filters["maxPrice"]
    ):
        errors["minPrice"] = "Minimum fiyat, maksimum fiyattan büyük olamaz."

    if "city" in params and params.get("city") is not None:
        city = clean_str(params.get("city"))
        if len(city) > SEARCH_RULES["city"]["max"]:
            errors["city"] = f"Şehir en fazla {SEARCH_RULES['city']['max']} karakter olabilir."
        else:
            filters["city"] = city

    if params.get("condition") not in (None, ""):
        cond = clean_str(params.get("condition"))
        if cond and cond not in ALLOWED_CONDITIONS:
            errors["condition"] = "Geçersiz ürün durumu seçimi."
        else:
            filters["condition"] = cond

    if params.get("sort") not in (None, ""):
        sort = clean_str(params.get("sort"))
        if sort and sort not in ALLOWED_SORTS:
            errors["sort"] = "Geçersiz sıralama seçeneği."
        elif sort:
            filters["sort"] = sort

    if params.get("page") not in (None, ""):
        try:
            page = parse_positive_int(params.get("page"))
            if page is None or page < SEARCH_RULES["page"]["min"] or page > SEARCH_RULES["page"]["max"]:
                raise ValueError()
            filters["page"] = page
        except ValueError:
            errors["page"] = (
                f"Sayfa numarası {SEARCH_RULES['page']['min']}-{SEARCH_RULES['page']['max']} arasında olmalıdır."
            )

    if params.get("limit") not in (None, ""):
        try:
            limit = parse_positive_int(params.get("limit"))
            if limit is None or limit < SEARCH_RULES["limit"]["min"] or limit > SEARCH_RULES["limit"]["max"]:
                raise ValueError()
            filters["limit"] = limit
        except ValueError:
            errors["limit"] = (
                f"Sayfa boyutu {SEARCH_RULES['limit']['min']}-{SEARCH_RULES['limit']['max']} arasında olmalıdır."
            )

    return errors, filters


def validate_favorite_order(body: dict[str, Any] | None) -> tuple[dict[str, str], list[int]]:
    data = body if isinstance(body, dict) else {}
    raw_list = data.get("listingIds")
    if not isinstance(raw_list, list) or len(raw_list) == 0:
        return {"listingIds": "Sıralama için en az bir ilan kimliği gönderilmelidir."}, []
    if len(raw_list) > SEARCH_RULES["reorderMax"]:
        return {
            "listingIds": f"Tek seferde en fazla {SEARCH_RULES['reorderMax']} favori sıralanabilir."
        }, []

    seen: set[int] = set()
    ids: list[int] = []
    for item in raw_list:
        try:
            lid = parse_positive_int(item)
            if lid is None:
                raise ValueError()
        except ValueError:
            return {"listingIds": "Tüm ilan kimlikleri pozitif tam sayı olmalıdır."}, []
        if lid in seen:
            return {"listingIds": "Aynı ilan kimliği listede birden fazla kez bulunamaz."}, []
        seen.add(lid)
        ids.append(lid)
    return {}, ids
