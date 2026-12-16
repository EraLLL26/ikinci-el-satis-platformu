"""Kimlik doğrulama ve profil uç noktaları (/api/auth/*, /api/users/*)."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth_utils import clear_auth_cookie, require_auth, set_auth_cookie
from ..db import get_db
from ..validators import (
    clean_str,
    validate_password_change,
    validate_profile,
    validate_register,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")
users_bp = Blueprint("users", __name__, url_prefix="/api/users")

DUMMY_HASH = generate_password_hash("dummy-password-1")


@auth_bp.post("/register")
def register():
    body = request.get_json(silent=True) or {}
    errors = validate_register(body)
    if errors:
        return jsonify({"message": "Girdiler geçersiz.", "errors": errors}), 400

    full_name = clean_str(body.get("fullName"))
    email = clean_str(body.get("email")).lower()
    db = get_db()

    exists = db.execute("SELECT 1 FROM Users WHERE Email = ?", (email,)).fetchone()
    if exists:
        return (
            jsonify(
                {
                    "message": "Bu e-posta ile zaten bir hesap var.",
                    "errors": {"email": "Bu e-posta kayıtlı."},
                }
            ),
            409,
        )

    pw_hash = generate_password_hash(body["password"])
    try:
        db.execute(
            "INSERT INTO Users (FullName, Email, PasswordHash) VALUES (?, ?, ?)",
            (full_name, email, pw_hash),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return (
            jsonify(
                {
                    "message": "Bu e-posta ile zaten bir hesap var.",
                    "errors": {"email": "Bu e-posta kayıtlı."},
                }
            ),
            409,
        )

    return jsonify({"message": "Kayıt başarılı. Giriş yapabilirsiniz."}), 201


@auth_bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    email = clean_str(body.get("email")).lower()
    password = body.get("password")
    if not email or not isinstance(password, str) or not password:
        return jsonify({"message": "E-posta ve şifre zorunludur."}), 400

    db = get_db()
    user = db.execute(
        "SELECT UserId, FullName, Email, PasswordHash, Role, IsBanned FROM Users WHERE Email = ?",
        (email,),
    ).fetchone()

    ok = check_password_hash(user["PasswordHash"] if user else DUMMY_HASH, password)
    if not user or not ok:
        return jsonify({"message": "E-posta veya şifre hatalı."}), 401
    if user["IsBanned"]:
        return jsonify({"message": "Hesabınız engellenmiştir."}), 403

    resp = jsonify(
        {
            "message": "Giriş başarılı.",
            "user": {"id": user["UserId"], "fullName": user["FullName"], "role": user["Role"]},
        }
    )
    set_auth_cookie(resp, int(user["UserId"]), str(user["Role"]))
    return resp, 200


@auth_bp.post("/logout")
def logout():
    resp = jsonify({"message": "Çıkış yapıldı."})
    clear_auth_cookie(resp)
    return resp, 200


@users_bp.get("/me")
@require_auth
def get_me():
    db = get_db()
    u = db.execute(
        "SELECT UserId, FullName, Email, Phone, City, Bio, Role, IsBanned, CreatedAt FROM Users WHERE UserId = ?",
        (g.user["id"],),
    ).fetchone()
    if not u or u["IsBanned"]:
        resp = jsonify({"message": "Oturum geçersiz."})
        clear_auth_cookie(resp)
        return resp, 401

    return jsonify(
        {
            "id": u["UserId"],
            "fullName": u["FullName"],
            "email": u["Email"],
            "phone": u["Phone"],
            "city": u["City"],
            "bio": u["Bio"],
            "role": u["Role"],
            "createdAt": u["CreatedAt"],
        }
    )


@users_bp.put("/me")
@require_auth
def update_me():
    body = request.get_json(silent=True) or {}
    errors = validate_profile(body)
    if errors:
        return jsonify({"message": "Girdiler geçersiz.", "errors": errors}), 400

    db = get_db()
    db.execute(
        "UPDATE Users SET FullName = ?, Phone = ?, City = ?, Bio = ? WHERE UserId = ?",
        (
            clean_str(body.get("fullName")),
            clean_str(body.get("phone")) or None,
            clean_str(body.get("city")) or None,
            clean_str(body.get("bio")) or None,
            g.user["id"],
        ),
    )
    db.commit()
    return jsonify({"message": "Profil güncellendi."})


@users_bp.put("/me/password")
@require_auth
def update_password():
    body = request.get_json(silent=True) or {}
    errors = validate_password_change(body)
    if errors:
        return jsonify({"message": "Girdiler geçersiz.", "errors": errors}), 400

    db = get_db()
    row = db.execute(
        "SELECT PasswordHash FROM Users WHERE UserId = ?", (g.user["id"],)
    ).fetchone()
    if not row:
        return jsonify({"message": "Oturum geçersiz."}), 401

    if not check_password_hash(row["PasswordHash"], body["currentPassword"]):
        return (
            jsonify(
                {
                    "message": "Girdiler geçersiz.",
                    "errors": {"currentPassword": "Mevcut şifre hatalı."},
                }
            ),
            400,
        )

    db.execute(
        "UPDATE Users SET PasswordHash = ? WHERE UserId = ?",
        (generate_password_hash(body["newPassword"]), g.user["id"]),
    )
    db.commit()
    return jsonify({"message": "Şifre değiştirildi."})
