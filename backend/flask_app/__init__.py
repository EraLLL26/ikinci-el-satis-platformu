# Flask uygulamasini olusturan ana dosya
import os
from flask import Flask, jsonify, send_from_directory

from .db import DEFAULT_DB_PATH, close_db, init_db
from .ornek_veri import seed_database
from .routes.auth import auth_bp, users_bp
from .routes.favoriler import favorites_bp
from .routes.kategoriler import categories_bp
from .routes.listings import listings_bp
from .routes.sepet import cart_bp, orders_bp
from .routes.yonetim import admin_bp

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)

    # Temel Flask ve guvenli session cerez ayarlari
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "ikinciel-gelistirme-gizli-anahtari-32karakter")
    app.config["DATABASE"] = DEFAULT_DB_PATH
    app.config["SEED_ON_START"] = True
    app.config["SESSION_COOKIE_NAME"] = "token"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Strict"
    app.config["SESSION_COOKIE_SECURE"] = False

    if test_config:
        app.config.update(test_config)

    # Her istek sonunda veritabani baglantisini kapat
    app.teardown_appcontext(close_db)

    # Veritabani tablolarini (ve ornek verileri) hazirla
    if app.config.get("SEED_ON_START", True):
        seed_database(app.config["DATABASE"])
    else:
        init_db(app.config["DATABASE"])

    # API route modullerini kaydet
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(admin_bp)

    # Temel guvenlik basliklari
    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "SAMEORIGIN"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return resp

    # Tanimli olmayan API adresleri icin 404 JSON don
    @app.route("/api/<path:yol>", methods=["GET", "POST", "PUT", "DELETE"])
    def api_not_found(yol):
        return jsonify({"message": "Bulunamadı."}), 404

    # Frontend HTML, CSS, JS dosyalarini sun
    @app.get("/")
    def index_page():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def frontend_files(filename):
        return send_from_directory(FRONTEND_DIR, filename)

    return app
