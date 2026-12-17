# Form ve arama girdileri icin dogrulama kurallari
import math
import re

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_RE = re.compile(r"^[0-9+\s()-]{10,20}$")
INT_RE = re.compile(r"^\d+$")
PRICE_RE = re.compile(r"^-?\d+(\.\d{1,2})?$")
EXPIRY_RE = re.compile(r"^(0[1-9]|1[0-2])/\d{2}$")
CVV_RE = re.compile(r"^\d{3,4}$")

ALLOWED_CONDITIONS = ("New", "LikeNew", "Good", "Fair")
ALLOWED_SORTS = ("popular", "newest", "price_asc", "price_desc")
ALLOWED_FAV_SORTS = ("custom", "popular", "newest", "price_asc", "price_desc")
ALLOWED_ROLES = ("User", "Admin")
ALLOWED_REPORT_STATUSES = ("Open", "Reviewed", "Dismissed")
ALLOWED_SIMULATE_RESULTS = ("success", "fail")


def clean_str(value):
    # Metin degilse bos doner, metinse bastaki/sondaki bosluklari siler
    if isinstance(value, str):
        return value.strip()
    return ""


def _check_full_name(value, errors):
    name = clean_str(value)
    if len(name) < 2 or len(name) > 100:
        errors["fullName"] = "Ad soyad 2-100 karakter olmalıdır."


def _check_password(value, errors, field="password"):
    if not isinstance(value, str) or len(value) < 8 or len(value) > 64:
        errors[field] = "Şifre 8-64 karakter olmalıdır."
    elif not re.search(r"[A-Za-z]", value) or not re.search(r"[0-9]", value):
        errors[field] = "Şifre en az bir harf ve bir rakam içermelidir."
    elif len(value.encode("utf-8")) > 72:
        errors[field] = "Şifre çok uzun (bcrypt sınırı)."


def validate_register(body):
    data = body if isinstance(body, dict) else {}
    errors = {}
    _check_full_name(data.get("fullName"), errors)

    email = clean_str(data.get("email")).lower()
    if not email:
        errors["email"] = "E-posta zorunludur."
    elif len(email) > 150 or not EMAIL_RE.match(email):
        errors["email"] = "Geçerli bir e-posta giriniz."

    _check_password(data.get("password"), errors)
    return errors


def validate_profile(body):
    data = body if isinstance(body, dict) else {}
    errors = {}
    _check_full_name(data.get("fullName"), errors)

    phone = clean_str(data.get("phone"))
    if phone and not PHONE_RE.match(phone):
        errors["phone"] = "Telefon 10-20 karakter olmalı ve yalnızca rakam, +, (, ), - içerebilir."
    if len(clean_str(data.get("city"))) > 60:
        errors["city"] = "Şehir en fazla 60 karakter olabilir."
    if len(clean_str(data.get("bio"))) > 500:
        errors["bio"] = "Hakkımda en fazla 500 karakter olabilir."
    return errors


def validate_password_change(body):
    data = body if isinstance(body, dict) else {}
    errors = {}
    if not isinstance(data.get("currentPassword"), str) or not data.get("currentPassword"):
        errors["currentPassword"] = "Mevcut şifre zorunludur."
    _check_password(data.get("newPassword"), errors, field="newPassword")
    return errors


def parse_positive_int(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Gecersiz sayi")
    raw = str(value) if isinstance(value, int) else clean_str(value)
    if not INT_RE.match(raw):
        raise ValueError("Gecersiz sayi")
    num = int(raw)
    if num <= 0:
        raise ValueError("Pozitif olmali")
    return num


def parse_price(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValueError("Gecersiz fiyat")
    raw = str(value) if isinstance(value, (int, float)) else clean_str(value).replace(",", ".")
    if not PRICE_RE.match(raw):
        raise ValueError("Gecersiz fiyat")
    num = float(raw)
    if not math.isfinite(num):
        raise ValueError("Gecersiz fiyat")
    return num


def escape_like(value):
    # SQL LIKE aramasindaki %, _ karakterlerini guvenli hale getirir
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def validate_listing_query(query):
    params = query if query is not None else {}
    errors = {}
    filters = {
        "q": "",
        "categoryId": None,
        "minPrice": None,
        "maxPrice": None,
        "city": "",
        "condition": "",
        "sort": "popular",
        "page": 1,
        "limit": 24,
    }

    # Arama kelimesi
    q = clean_str(params.get("q"))
    if len(q) > 100:
        errors["q"] = "Arama metni en fazla 100 karakter olabilir."
    else:
        filters["q"] = q

    # Kategori
    if params.get("categoryId") not in (None, ""):
        try:
            filters["categoryId"] = parse_positive_int(params.get("categoryId"))
        except ValueError:
            errors["categoryId"] = "Geçerli bir kategori seçiniz."

    # Min / Max fiyat
    if params.get("minPrice") not in (None, ""):
        try:
            min_p = parse_price(params.get("minPrice"))
            if min_p is None or min_p < 0 or min_p > 10000000:
                raise ValueError()
            filters["minPrice"] = min_p
        except ValueError:
            errors["minPrice"] = "Minimum fiyat 0 ile 10.000.000 arasında olmalıdır."

    if params.get("maxPrice") not in (None, ""):
        try:
            max_p = parse_price(params.get("maxPrice"))
            if max_p is None or max_p < 0 or max_p > 10000000:
                raise ValueError()
            filters["maxPrice"] = max_p
        except ValueError:
            errors["maxPrice"] = "Maksimum fiyat 0 ile 10.000.000 arasında olmalıdır."

    if filters["minPrice"] is not None and filters["maxPrice"] is not None:
        if filters["minPrice"] > filters["maxPrice"]:
            errors["minPrice"] = "Minimum fiyat, maksimum fiyattan büyük olamaz."

    # Sehir, durum, siralama
    city = clean_str(params.get("city"))
    if len(city) > 60:
        errors["city"] = "Şehir en fazla 60 karakter olabilir."
    else:
        filters["city"] = city

    cond = clean_str(params.get("condition"))
    if cond:
        if cond not in ALLOWED_CONDITIONS:
            errors["condition"] = "Geçersiz ürün durumu seçimi."
        else:
            filters["condition"] = cond

    sort = clean_str(params.get("sort"))
    if sort:
        if sort not in ALLOWED_SORTS:
            errors["sort"] = "Geçersiz sıralama seçeneği."
        else:
            filters["sort"] = sort

    # Sayfalama
    if params.get("page") not in (None, ""):
        try:
            page = parse_positive_int(params.get("page"))
            if page is None or page < 1 or page > 1000:
                raise ValueError()
            filters["page"] = page
        except ValueError:
            errors["page"] = "Sayfa numarası 1-1000 arasında olmalıdır."

    if params.get("limit") not in (None, ""):
        try:
            limit = parse_positive_int(params.get("limit"))
            if limit is None or limit < 1 or limit > 48:
                raise ValueError()
            filters["limit"] = limit
        except ValueError:
            errors["limit"] = "Sayfa boyutu 1-48 arasında olmalıdır."

    return errors, filters


def validate_favorite_order(body):
    data = body if isinstance(body, dict) else {}
    raw_list = data.get("listingIds")

    if not isinstance(raw_list, list) or len(raw_list) == 0:
        return {"listingIds": "Sıralama için en az bir ilan kimliği gönderilmelidir."}, []
    if len(raw_list) > 200:
        return {"listingIds": "Tek seferde en fazla 200 favori sıralanabilir."}, []

    ids = []
    for item in raw_list:
        try:
            lid = parse_positive_int(item)
            if lid is None:
                raise ValueError()
        except ValueError:
            return {"listingIds": "Tüm ilan kimlikleri pozitif tam sayı olmalıdır."}, []
        if lid in ids:
            return {"listingIds": "Aynı ilan kimliği listede birden fazla kez bulunamaz."}, []
        ids.append(lid)

    return {}, ids


def validate_checkout(body):
    # Simule odeme formu kontrolleri
    data = body if isinstance(body, dict) else {}
    errors = {}

    holder = clean_str(data.get("cardHolder"))
    if len(holder) < 2 or len(holder) > 100:
        errors["cardHolder"] = "Kart üzerindeki ad soyad 2-100 karakter olmalıdır."

    digits = clean_str(data.get("cardNumber")).replace(" ", "").replace("-", "")
    if not digits.isdigit() or len(digits) != 16:
        errors["cardNumber"] = "Kart numarası 16 haneli rakam olmalıdır."

    expiry = clean_str(data.get("expiry"))
    if not EXPIRY_RE.match(expiry):
        errors["expiry"] = "Son kullanma tarihi AA/YY formatında olmalıdır (örn. 12/28)."

    cvv = clean_str(data.get("cvv"))
    if not CVV_RE.match(cvv):
        errors["cvv"] = "CVV 3 veya 4 haneli rakam olmalıdır."

    address = clean_str(data.get("shippingAddress"))
    if len(address) < 10 or len(address) > 300:
        errors["shippingAddress"] = "Teslimat adresi 10-300 karakter olmalıdır."

    sim = clean_str(data.get("simulateResult")) or "success"
    if sim not in ALLOWED_SIMULATE_RESULTS:
        errors["simulateResult"] = "Geçersiz ödeme simülasyon seçeneği."

    return errors, {
        "cardHolder": holder,
        "cardLast4": digits[-4:] if len(digits) >= 4 else "",
        "shippingAddress": address,
        "simulateResult": sim,
    }


def validate_banned_word(body):
    data = body if isinstance(body, dict) else {}
    word = clean_str(data.get("word"))
    if len(word) < 2 or len(word) > 50:
        return {"word": "Yasaklı kelime 2-50 karakter olmalıdır."}, ""
    return {}, word


def validate_admin_user_update(body):
    data = body if isinstance(body, dict) else {}
    errors = {}
    cleaned = {}

    if "fullName" in data:
        _check_full_name(data.get("fullName"), errors)
        cleaned["fullName"] = clean_str(data.get("fullName"))

    if "city" in data:
        city = clean_str(data.get("city"))
        if len(city) > 60:
            errors["city"] = "Şehir en fazla 60 karakter olabilir."
        cleaned["city"] = city or None

    if "role" in data:
        role = clean_str(data.get("role"))
        if role not in ALLOWED_ROLES:
            errors["role"] = "Rol yalnızca 'User' veya 'Admin' olabilir."
        cleaned["role"] = role

    if "isBanned" in data:
        if not isinstance(data.get("isBanned"), bool):
            errors["isBanned"] = "Engel durumu boolean (true/false) olmalıdır."
        else:
            cleaned["isBanned"] = data.get("isBanned")

    if "banReason" in data:
        reason = clean_str(data.get("banReason"))
        if len(reason) > 300:
            errors["banReason"] = "Engel sebebi en fazla 300 karakter olabilir."
        cleaned["banReason"] = reason or None

    if not cleaned and not errors:
        errors["body"] = "Güncellenecek en az bir alan gönderilmelidir."

    return errors, cleaned


def validate_report_status(body):
    data = body if isinstance(body, dict) else {}
    status = clean_str(data.get("status"))
    if status not in ALLOWED_REPORT_STATUSES:
        return {"status": "Rapor durumu Open, Reviewed veya Dismissed olmalıdır."}, ""
    return {}, status


def validate_listing_payload(body):
    # Ilan ekleme ve duzenleme dogrulamalari (Eral'in moduluyle uyumlu)
    data = body if isinstance(body, dict) else {}
    errors = {}

    title = clean_str(data.get("title"))
    if len(title) < 5 or len(title) > 100:
        errors["title"] = "İlan başlığı 5-100 karakter olmalıdır."

    description = clean_str(data.get("description"))
    if len(description) < 10 or len(description) > 2000:
        errors["description"] = "İlan açıklaması 10-2000 karakter olmalıdır."

    category_id = None
    try:
        category_id = parse_positive_int(data.get("categoryId"))
        if category_id is None:
            raise ValueError()
    except ValueError:
        errors["categoryId"] = "Geçerli bir kategori seçiniz."

    price = None
    try:
        price = parse_price(data.get("price"))
        if price is None or price <= 0 or price > 10000000:
            raise ValueError()
    except ValueError:
        errors["price"] = "Fiyat 0'dan büyük ve en fazla 10.000.000 ₺ olmalıdır."

    condition = clean_str(data.get("condition")) or "Good"
    if condition not in ALLOWED_CONDITIONS:
        errors["condition"] = "Geçersiz ürün durumu seçimi."

    city = clean_str(data.get("city"))
    if len(city) > 60:
        errors["city"] = "Şehir en fazla 60 karakter olabilir."

    image_url = clean_str(data.get("imageUrl"))
    if image_url:
        lowered = image_url.lower()
        if len(image_url) > 300:
            errors["imageUrl"] = "Görsel adresi en fazla 300 karakter olabilir."
        elif not (lowered.startswith("https://") or lowered.startswith("http://") or lowered.startswith("img/")):
            errors["imageUrl"] = "Görsel adresi http://, https:// veya img/ ile başlamalıdır."

    return errors, {
        "title": title,
        "description": description,
        "categoryId": category_id,
        "price": price,
        "condition": condition,
        "city": city or None,
        "imageUrl": image_url or None,
    }
