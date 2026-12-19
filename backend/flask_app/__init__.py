"""İkinci El Alım-Satım Platformu — Python Flask uygulama fabrikası."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, send_from_directory
from werkzeug.exceptions import BadRequest

from .db import DEFAULT_DB_PATH, close_db, init_db
from .routes.admin import admin_bp
from .routes.auth import auth_bp, users_bp
from .routes.cart import cart_bp, orders_bp
from .routes.categories import categories_bp
from .routes.favorites import favorites_bp
from .routes.listings import listings_bp
from .routes.messages import messages_bp
from .routes.offers import offers_bp
from .routes.sellers import reports_bp, sellers_bp
from .seed import seed_database

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "ikinciel-dev-secret-key-min-32-chars-change-in-prod"),
        DATABASE=str(DEFAULT_DB_PATH),
        COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
        SEED_ON_START=True,
        JSON_AS_ASCII=False,
    )
    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)

    if app.config.get("SEED_ON_START", True):
        seed_database(app.config["DATABASE"])
    else:
        init_db(app.config["DATABASE"])

    # API Blueprint kayıtları
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(offers_bp)
    app.register_blueprint(messages_bp)
    app.register_blueprint(sellers_bp)
    app.register_blueprint(reports_bp)

    # Güvenlik başlıkları
    @app.after_request
    def add_security_headers(resp: Response) -> Response:
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return resp

    # Bilinmeyen API uçları -> JSON 404
    @app.route("/api/<path:_subpath>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def api_not_found(_subpath: str):
        return jsonify({"message": "Bulunamadı."}), 404

    # Frontend statik dosyalarını sun
    @app.get("/")
    def index_page():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def frontend_files(filename: str):
        return send_from_directory(FRONTEND_DIR, filename)

    @app.errorhandler(BadRequest)
    def handle_bad_request(_err: BadRequest):
        return jsonify({"message": "Geçersiz istek."}), 400

    return app
