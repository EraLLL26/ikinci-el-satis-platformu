# Flask session ile oturum ve yetki kontrolleri
from flask import g, jsonify, session
from .db import get_db


def set_auth_cookie(resp, user_id, role):
    # Flask'in kendi guvenli session cerezine kullanici bilgisi yazilir
    session["user_id"] = user_id
    session["role"] = role
    return resp


def clear_auth_cookie(resp):
    session.clear()
    return resp


def _load_logged_in_user():
    # Oturumdaki kullaniciyi veritabanindan kontrol eder
    user_id = session.get("user_id")
    if not user_id:
        return None, 401, "Giriş yapmalısınız."

    db = get_db()
    user = db.execute(
        "SELECT UserId, Role, IsBanned FROM Users WHERE UserId = ?",
        (user_id,),
    ).fetchone()

    if not user:
        session.clear()
        return None, 401, "Oturum geçersiz."

    if user["IsBanned"]:
        session.clear()
        return None, 403, "Hesabınız engellenmiştir."

    return {"id": int(user["UserId"]), "role": user["Role"]}, 200, ""


def require_auth(fn):
    # Giris yapmamis kullanicilari engeller (401)
    def wrapper(*args, **kwargs):
        user, status, msg = _load_logged_in_user()
        if not user:
            return jsonify({"message": msg}), status
        g.user = user
        return fn(*args, **kwargs)

    wrapper.__name__ = fn.__name__
    return wrapper


def require_admin(fn):
    # Sadece Admin rolune izin verir (normal kullaniciya 403)
    def wrapper(*args, **kwargs):
        user, status, msg = _load_logged_in_user()
        if not user:
            return jsonify({"message": msg}), status
        if user["role"] != "Admin":
            return jsonify({"message": "Bu işlem için yönetici yetkisi gerekir."}), 403
        g.user = user
        return fn(*args, **kwargs)

    wrapper.__name__ = fn.__name__
    return wrapper


def optional_auth(fn):
    # Giris varsa kullaniciyi yukler, yoksa ziyaretci olarak devam eder
    def wrapper(*args, **kwargs):
        user, _, _ = _load_logged_in_user()
        g.user = user
        return fn(*args, **kwargs)

    wrapper.__name__ = fn.__name__
    return wrapper
