"""İlan arama, filtreleme, sıralama ve detay API'si (/api/listings)."""

from __future__ import annotations

import math
from typing import Any

from flask import Blueprint, g, jsonify, request

from ..auth_utils import optional_auth, require_auth
from ..db import get_db, tr_lower
from ..validators import (
    escape_like,
    parse_positive_int,
    validate_listing_payload,
    validate_listing_query,
)

listings_bp = Blueprint("listings", __name__, url_prefix="/api/listings")

# Sıralama beyaz listesi (SQL Injection önlemi)
ORDER_BY_MAP = {
    "popular": "FavoriteCount DESC, l.CreatedAt DESC, l.ListingId DESC",
    "newest": "l.CreatedAt DESC, l.ListingId DESC",
    "price_asc": "l.Price ASC, l.CreatedAt DESC",
    "price_desc": "l.Price DESC, l.CreatedAt DESC",
}


def _map_listing(row: Any) -> dict[str, Any]:
    return {
        "id": row["ListingId"],
        "title": row["Title"],
        "description": row["Description"],
        "price": float(row["Price"]),
        "condition": row["Condition"],
        "city": row["City"],
        "status": row["Status"],
        "viewCount": row["ViewCount"],
        "createdAt": row["CreatedAt"],
        "categoryId": row["CategoryId"],
        "categoryName": row["CategoryName"],
        "sellerId": row["SellerId"],
        "sellerName": row["SellerName"],
        "imageUrl": row["ImageUrl"],
        "favoriteCount": row["FavoriteCount"] or 0,
        "isFavorited": bool(row["IsFavorited"]),
        "inCart": bool(row["InCart"]) if "InCart" in row.keys() else False,
    }


@listings_bp.get("")
@listings_bp.get("/")
@optional_auth
def search_listings():
    errors, filters = validate_listing_query(request.args)
    if errors:
        return jsonify({"message": "Filtre parametreleri geçersiz.", "errors": errors}), 400

    where_parts = ["l.Status = 'Active'", "u.IsBanned = 0"]
    params: list[Any] = []

    if filters["q"]:
        pattern = f"%{escape_like(tr_lower(filters['q']))}%"
        where_parts.append("(tr_lower(l.Title) LIKE ? ESCAPE '\\' OR tr_lower(l.Description) LIKE ? ESCAPE '\\')")
        params.extend([pattern, pattern])

    if filters["categoryId"] is not None:
        where_parts.append("l.CategoryId = ?")
        params.append(filters["categoryId"])

    if filters["minPrice"] is not None:
        where_parts.append("l.Price >= ?")
        params.append(filters["minPrice"])

    if filters["maxPrice"] is not None:
        where_parts.append("l.Price <= ?")
        params.append(filters["maxPrice"])

    if filters["city"]:
        city_pattern = f"%{escape_like(tr_lower(filters['city']))}%"
        where_parts.append("tr_lower(l.City) LIKE ? ESCAPE '\\'")
        params.append(city_pattern)

    if filters["condition"]:
        where_parts.append("l.Condition = ?")
        params.append(filters["condition"])

    where_sql = " AND ".join(where_parts)
    order_by_sql = ORDER_BY_MAP.get(filters["sort"], ORDER_BY_MAP["popular"])
    offset = (filters["page"] - 1) * filters["limit"]
    viewer_id = g.user["id"] if g.user else 0

    db = get_db()
    total = db.execute(
        f"""
        SELECT COUNT(*) AS Total
        FROM Listings l
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE {where_sql}
        """,
        params,
    ).fetchone()["Total"]

    rows = db.execute(
        f"""
        SELECT
            l.ListingId,
            l.Title,
            l.Description,
            l.Price,
            l.Condition,
            l.City,
            l.Status,
            l.ViewCount,
            l.CreatedAt,
            l.CategoryId,
            c.Name AS CategoryName,
            l.SellerId,
            u.FullName AS SellerName,
            (
                SELECT li.ImageUrl
                FROM ListingImages li
                WHERE li.ListingId = l.ListingId
                ORDER BY li.SortOrder ASC, li.ImageId ASC
                LIMIT 1
            ) AS ImageUrl,
            (
                SELECT COUNT(*)
                FROM Favorites f
                WHERE f.ListingId = l.ListingId
            ) AS FavoriteCount,
            CASE WHEN uf.UserId IS NOT NULL THEN 1 ELSE 0 END AS IsFavorited,
            CASE WHEN uc.UserId IS NOT NULL THEN 1 ELSE 0 END AS InCart
        FROM Listings l
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        LEFT JOIN Favorites uf
            ON uf.ListingId = l.ListingId AND uf.UserId = ?
        LEFT JOIN CartItems uc
            ON uc.ListingId = l.ListingId AND uc.UserId = ?
        WHERE {where_sql}
        ORDER BY {order_by_sql}
        LIMIT ? OFFSET ?
        """,
        [viewer_id, viewer_id, *params, filters["limit"], offset],
    ).fetchall()

    return jsonify(
        {
            "items": [_map_listing(r) for r in rows],
            "total": total,
            "page": filters["page"],
            "limit": filters["limit"],
            "totalPages": max(1, math.ceil(total / filters["limit"])),
            "filters": filters,
        }
    )


def _fetch_listing_detail_row(db: Any, listing_id: int, viewer_id: int, *, allow_sold: bool = False):
    status_clause = "l.Status IN ('Active', 'Sold')" if allow_sold else "l.Status = 'Active'"
    return db.execute(
        f"""
        SELECT
            l.ListingId,
            l.Title,
            l.Description,
            l.Price,
            l.Condition,
            l.City,
            l.Status,
            l.ViewCount,
            l.CreatedAt,
            l.CategoryId,
            c.Name AS CategoryName,
            l.SellerId,
            u.FullName AS SellerName,
            u.City AS SellerCity,
            (
                SELECT li.ImageUrl
                FROM ListingImages li
                WHERE li.ListingId = l.ListingId
                ORDER BY li.SortOrder ASC, li.ImageId ASC
                LIMIT 1
            ) AS ImageUrl,
            (
                SELECT COUNT(*)
                FROM Favorites f
                WHERE f.ListingId = l.ListingId
            ) AS FavoriteCount,
            CASE WHEN uf.UserId IS NOT NULL THEN 1 ELSE 0 END AS IsFavorited,
            CASE WHEN uc.UserId IS NOT NULL THEN 1 ELSE 0 END AS InCart
        FROM Listings l
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        LEFT JOIN Favorites uf
            ON uf.ListingId = l.ListingId AND uf.UserId = ?
        LEFT JOIN CartItems uc
            ON uc.ListingId = l.ListingId AND uc.UserId = ?
        WHERE l.ListingId = ? AND {status_clause} AND u.IsBanned = 0
        """,
        (viewer_id, viewer_id, listing_id),
    ).fetchone()


@listings_bp.get("/mine")
@require_auth
def my_listings():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            l.ListingId,
            l.Title,
            l.Description,
            l.Price,
            l.Condition,
            l.City,
            l.Status,
            l.ViewCount,
            l.CreatedAt,
            l.CategoryId,
            c.Name AS CategoryName,
            l.SellerId,
            u.FullName AS SellerName,
            (
                SELECT li.ImageUrl
                FROM ListingImages li
                WHERE li.ListingId = l.ListingId
                ORDER BY li.SortOrder ASC, li.ImageId ASC
                LIMIT 1
            ) AS ImageUrl,
            (
                SELECT COUNT(*)
                FROM Favorites f
                WHERE f.ListingId = l.ListingId
            ) AS FavoriteCount,
            0 AS IsFavorited,
            0 AS InCart
        FROM Listings l
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE l.SellerId = ? AND l.Status != 'Deleted'
        ORDER BY l.CreatedAt DESC, l.ListingId DESC
        """,
        (g.user["id"],),
    ).fetchall()

    items = [_map_listing(r) for r in rows]
    return jsonify({"items": items, "total": len(items)})


@listings_bp.post("")
@listings_bp.post("/")
@require_auth
def create_listing():
    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_listing_payload(body)
    if errors:
        return jsonify({"message": "İlan bilgileri geçersiz.", "errors": errors}), 400

    db = get_db()
    cat = db.execute(
        "SELECT CategoryId FROM Categories WHERE CategoryId = ?", (cleaned["categoryId"],)
    ).fetchone()
    if not cat:
        return (
            jsonify(
                {
                    "message": "İlan bilgileri geçersiz.",
                    "errors": {"categoryId": "Seçilen kategori bulunamadı."},
                }
            ),
            400,
        )

    with db:
        cur = db.execute(
            """
            INSERT INTO Listings (SellerId, CategoryId, Title, Description, Price, Condition, City, Status)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
            """,
            (
                g.user["id"],
                cleaned["categoryId"],
                cleaned["title"],
                cleaned["description"],
                cleaned["price"],
                cleaned["condition"],
                cleaned["city"],
            ),
        )
        listing_id = int(cur.lastrowid)
        if cleaned["imageUrl"]:
            db.execute(
                "INSERT INTO ListingImages (ListingId, ImageUrl, SortOrder) VALUES (?, ?, 0)",
                (listing_id, cleaned["imageUrl"]),
            )

    row = _fetch_listing_detail_row(db, listing_id, g.user["id"], allow_sold=True)
    return jsonify({"message": "İlanınız yayınlandı.", "listing": _map_listing(row)}), 201


@listings_bp.put("/<raw_id>")
@require_auth
def update_listing(raw_id: str):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    existing = db.execute(
        "SELECT ListingId, SellerId, Status FROM Listings WHERE ListingId = ? AND Status != 'Deleted'",
        (listing_id,),
    ).fetchone()
    if not existing:
        return jsonify({"message": "İlan bulunamadı."}), 404
    if existing["SellerId"] != g.user["id"]:
        return jsonify({"message": "Bu ilanı yalnızca sahibi düzenleyebilir."}), 403
    if existing["Status"] == "Sold":
        return jsonify({"message": "Satılmış ilan düzenlenemez."}), 409

    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_listing_payload(body)
    if errors:
        return jsonify({"message": "İlan bilgileri geçersiz.", "errors": errors}), 400

    cat = db.execute(
        "SELECT CategoryId FROM Categories WHERE CategoryId = ?", (cleaned["categoryId"],)
    ).fetchone()
    if not cat:
        return (
            jsonify(
                {
                    "message": "İlan bilgileri geçersiz.",
                    "errors": {"categoryId": "Seçilen kategori bulunamadı."},
                }
            ),
            400,
        )

    with db:
        db.execute(
            """
            UPDATE Listings
            SET CategoryId = ?, Title = ?, Description = ?, Price = ?, Condition = ?, City = ?, UpdatedAt = datetime('now')
            WHERE ListingId = ?
            """,
            (
                cleaned["categoryId"],
                cleaned["title"],
                cleaned["description"],
                cleaned["price"],
                cleaned["condition"],
                cleaned["city"],
                listing_id,
            ),
        )
        db.execute("DELETE FROM ListingImages WHERE ListingId = ?", (listing_id,))
        if cleaned["imageUrl"]:
            db.execute(
                "INSERT INTO ListingImages (ListingId, ImageUrl, SortOrder) VALUES (?, ?, 0)",
                (listing_id, cleaned["imageUrl"]),
            )

    row = _fetch_listing_detail_row(db, listing_id, g.user["id"], allow_sold=True)
    return jsonify({"message": "İlan güncellendi.", "listing": _map_listing(row)})


@listings_bp.delete("/<raw_id>")
@require_auth
def delete_listing(raw_id: str):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    existing = db.execute(
        "SELECT ListingId, SellerId, Status FROM Listings WHERE ListingId = ? AND Status != 'Deleted'",
        (listing_id,),
    ).fetchone()
    if not existing:
        return jsonify({"message": "İlan bulunamadı."}), 404
    if existing["SellerId"] != g.user["id"] and g.user["role"] != "Admin":
        return jsonify({"message": "Bu ilanı silme yetkiniz yok."}), 403

    with db:
        db.execute(
            "UPDATE Listings SET Status = 'Deleted', UpdatedAt = datetime('now') WHERE ListingId = ?",
            (listing_id,),
        )
        db.execute("DELETE FROM CartItems WHERE ListingId = ?", (listing_id,))

    return jsonify({"message": "İlan silindi.", "id": listing_id})


@listings_bp.get("/<raw_id>")
@optional_auth
def listing_detail(raw_id: str):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    viewer_id = g.user["id"] if g.user else 0
    db = get_db()
    row = _fetch_listing_detail_row(db, listing_id, viewer_id, allow_sold=False)

    if not row:
        return jsonify({"message": "İlan bulunamadı."}), 404

    img_rows = db.execute(
        "SELECT ImageId, ImageUrl, SortOrder FROM ListingImages WHERE ListingId = ? ORDER BY SortOrder ASC, ImageId ASC",
        (listing_id,),
    ).fetchall()

    dto = _map_listing(row)
    dto["sellerCity"] = row["SellerCity"]
    dto["images"] = [
        {"id": i["ImageId"], "url": i["ImageUrl"], "sortOrder": i["SortOrder"]}
        for i in img_rows
    ]
    return jsonify(dto)
