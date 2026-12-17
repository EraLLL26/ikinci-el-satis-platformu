# Favoriler ve ozel favori siralama API'si
import sqlite3
from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_auth
from ..db import get_db
from ..validators import ALLOWED_FAV_SORTS, clean_str, parse_positive_int, validate_favorite_order

favorites_bp = Blueprint("favorites", __name__, url_prefix="/api/favorites")

# Siralama secenekleri (SQL Injection engellemek icin sadece bu degerler kabul edilir)
FAV_ORDER_MAP = {
    "custom": "f.FavoriteOrder ASC, f.CreatedAt DESC",
    "popular": "FavoriteCount DESC, f.CreatedAt DESC",
    "newest": "f.CreatedAt DESC",
    "price_asc": "l.Price ASC, f.FavoriteOrder ASC",
    "price_desc": "l.Price DESC, f.FavoriteOrder ASC",
}


def get_fav_count(db, listing_id):
    row = db.execute("SELECT COUNT(*) AS Cnt FROM Favorites WHERE ListingId = ?", (listing_id,)).fetchone()
    return int(row["Cnt"]) if row else 0


@favorites_bp.get("")
@favorites_bp.get("/")
@require_auth
def list_favorites():
    sort = clean_str(request.args.get("sort")) or "custom"
    if sort not in ALLOWED_FAV_SORTS:
        return jsonify({"message": "Geçersiz sıralama seçeneği.", "errors": {"sort": "Geçersiz sıralama."}}), 400

    order_sql = FAV_ORDER_MAP[sort]
    db = get_db()
    rows = db.execute(
        f"""
        SELECT
            l.ListingId, l.Title, l.Description, l.Price, l.Condition, l.City,
            l.CreatedAt, l.CategoryId, c.Name AS CategoryName, l.SellerId, u.FullName AS SellerName,
            f.FavoriteOrder, f.CreatedAt AS FavoritedAt,
            (SELECT li.ImageUrl FROM ListingImages li WHERE li.ListingId = l.ListingId ORDER BY li.SortOrder ASC LIMIT 1) AS ImageUrl,
            (SELECT COUNT(*) FROM Favorites f2 WHERE f2.ListingId = l.ListingId) AS FavoriteCount
        FROM Favorites f
        JOIN Listings l ON l.ListingId = f.ListingId
        JOIN Categories c ON c.CategoryId = l.CategoryId
        JOIN Users u ON u.UserId = l.SellerId
        WHERE f.UserId = ? AND l.Status = 'Active' AND u.IsBanned = 0
        ORDER BY {order_sql}
        """,
        (g.user["id"],),
    ).fetchall()

    items = []
    for r in rows:
        items.append({
            "id": r["ListingId"],
            "title": r["Title"],
            "description": r["Description"],
            "price": float(r["Price"]),
            "condition": r["Condition"],
            "city": r["City"],
            "createdAt": r["CreatedAt"],
            "categoryId": r["CategoryId"],
            "categoryName": r["CategoryName"],
            "sellerId": r["SellerId"],
            "sellerName": r["SellerName"],
            "imageUrl": r["ImageUrl"],
            "favoriteOrder": r["FavoriteOrder"],
            "favoritedAt": r["FavoritedAt"],
            "favoriteCount": r["FavoriteCount"] or 0,
            "isFavorited": True,
        })

    return jsonify({"items": items, "total": len(items), "sort": sort})


@favorites_bp.put("/reorder")
@require_auth
def reorder_favorites():
    body = request.get_json(silent=True) or {}
    errors, listing_ids = validate_favorite_order(body)
    if errors:
        return jsonify({"message": "Sıralama verisi geçersiz.", "errors": errors}), 400

    db = get_db()
    for sira, listing_id in enumerate(listing_ids):
        db.execute(
            "UPDATE Favorites SET FavoriteOrder = ? WHERE UserId = ? AND ListingId = ?",
            (sira, g.user["id"], listing_id),
        )
    db.commit()
    return jsonify({"message": "Favori sıralaması kaydedildi.", "listingIds": listing_ids})


@favorites_bp.post("/<raw_id>")
@require_auth
def add_favorite(raw_id):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    ilan = db.execute(
        """
        SELECT l.ListingId FROM Listings l
        JOIN Users u ON u.UserId = l.SellerId
        WHERE l.ListingId = ? AND l.Status = 'Active' AND u.IsBanned = 0
        """,
        (listing_id,),
    ).fetchone()
    if not ilan:
        return jsonify({"message": "İlan bulunamadı veya artık aktif değil."}), 404

    yeni_eklendi = False
    try:
        row = db.execute(
            "SELECT COALESCE(MAX(FavoriteOrder) + 1, 0) AS NextOrder FROM Favorites WHERE UserId = ?",
            (g.user["id"],),
        ).fetchone()
        db.execute(
            "INSERT INTO Favorites (UserId, ListingId, FavoriteOrder) VALUES (?, ?, ?)",
            (g.user["id"], listing_id, int(row["NextOrder"])),
        )
        db.commit()
        yeni_eklendi = True
    except sqlite3.IntegrityError:
        # Zaten favorideyse hata vermeden devam et
        db.rollback()

    return jsonify({
        "message": "İlan favorilere eklendi." if yeni_eklendi else "İlan zaten favorilerinizde.",
        "listingId": listing_id,
        "isFavorited": True,
        "favoriteCount": get_fav_count(db, listing_id),
    }), (201 if yeni_eklendi else 200)


@favorites_bp.delete("/<raw_id>")
@require_auth
def remove_favorite(raw_id):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    db.execute("DELETE FROM Favorites WHERE UserId = ? AND ListingId = ?", (g.user["id"], listing_id))
    db.commit()

    return jsonify({
        "message": "İlan favorilerden çıkarıldı.",
        "listingId": listing_id,
        "isFavorited": False,
        "favoriteCount": get_fav_count(db, listing_id),
    })
