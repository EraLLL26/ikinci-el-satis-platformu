"""Güvenli HttpOnly çerez tabanlı oturum doğrulama yardımcıları."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

from flask import Response, current_app, g, jsonify, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

TOKEN_COOKIE = "token"
TOKEN_MAX_AGE = 2 * 60 * 60  # 2 saat


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="ikinciel-auth-v1")


def create_token(user_id: int, role: str) -> str:
    return _serializer().dumps({"id": user_id, "role": role})


def verify_token(token: str) -> dict[str, Any] | None:
    try:
        data = _serializer().loads(token, max_age=TOKEN_MAX_AGE)
        if isinstance(data, dict) and isinstance(data.get("id"), int):
            return data
    except (BadSignature, SignatureExpired):
        return None
    return None


def set_auth_cookie(resp: Response, user_id: int, role: str) -> Response:
    token = create_token(user_id, role)
    resp.set_cookie(
        TOKEN_COOKIE,
        token,
        httponly=True,
        samesite="Strict",
        secure=bool(current_app.config.get("COOKIE_SECURE", False)),
        max_age=TOKEN_MAX_AGE,
        path="/",
    )
    return resp


def clear_auth_cookie(resp: Response) -> Response:
    resp.delete_cookie(TOKEN_COOKIE, path="/", samesite="Strict")
    return resp


from .db import get_db


def require_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        token = request.cookies.get(TOKEN_COOKIE)
        if not token:
            return jsonify({"message": "Giriş yapmalısınız."}), 401
        payload = verify_token(token)
        if not payload:
            resp = jsonify({"message": "Oturum geçersiz veya süresi dolmuş."})
            clear_auth_cookie(resp)
            return resp, 401
        user_row = get_db().execute(
            "SELECT UserId, Role, IsBanned FROM Users WHERE UserId = ?",
            (payload["id"],),
        ).fetchone()
        if not user_row:
            resp = jsonify({"message": "Oturum geçersiz."})
            clear_auth_cookie(resp)
            return resp, 401
        if user_row["IsBanned"]:
            resp = jsonify({"message": "Hesabınız engellenmiştir."})
            clear_auth_cookie(resp)
            return resp, 403
        g.user = {"id": int(user_row["UserId"]), "role": str(user_row["Role"])}
        return fn(*args, **kwargs)

    return wrapper


def require_admin(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    @require_auth
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not g.user or g.user.get("role") != "Admin":
            return jsonify({"message": "Bu işlem için yönetici yetkisi gerekir."}), 403
        return fn(*args, **kwargs)

    return wrapper


def optional_auth(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        token = request.cookies.get(TOKEN_COOKIE)
        g.user = verify_token(token) if token else None
        return fn(*args, **kwargs)

    return wrapper
