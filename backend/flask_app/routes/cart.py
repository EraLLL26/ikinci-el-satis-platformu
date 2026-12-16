"""Sepet, simüle ödeme ve sipariş geçmişi API'si (/api/cart, /api/orders)."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_auth
from ..db import get_db
from ..validators import parse_positive_int, validate_checkout

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")
orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


def _cart_count(db: sqlite3.Connection, user_id: int) -> int:
    row = db.execute(
        """
        SELECT COUNT(*) AS Cnt
        FROM CartItems ci
        INNER JOIN Listings l ON l.ListingId = ci.ListingId
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE ci.UserId = ? AND l.Status = 'Active' AND u.IsBanned = 0
        """,
        (user_id,),
    ).fetchone()
    return int(row["Cnt"]) if row else 0


@cart_bp.get("")
@cart_bp.get("/")
@require_auth
def get_cart():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            ci.CartItemId,
            ci.AddedAt,
            l.ListingId,
            l.Title,
            l.Price,
            l.Condition,
            l.City,
            l.Status,
            l.SellerId,
            u.FullName AS SellerName,
            u.IsBanned AS SellerBanned,
            c.CategoryId,
            c.Name AS CategoryName,
            (
                SELECT li.ImageUrl
                FROM ListingImages li
                WHERE li.ListingId = l.ListingId
                ORDER BY li.SortOrder ASC, li.ImageId ASC
                LIMIT 1
            ) AS ImageUrl
        FROM CartItems ci
        INNER JOIN Listings l ON l.ListingId = ci.ListingId
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE ci.UserId = ?
        ORDER BY ci.AddedAt DESC
        """,
        (g.user["id"],),
    ).fetchall()

    items = []
    total_amount = 0.0
    unavailable_count = 0
    for r in rows:
        is_available = (r["Status"] == "Active") and (not r["SellerBanned"]) and (r["SellerId"] != g.user["id"])
        price = float(r["Price"])
        if is_available:
            total_amount += price
        else:
            unavailable_count += 1
        items.append(
            {
                "cartItemId": r["CartItemId"],
                "id": r["ListingId"],
                "title": r["Title"],
                "price": price,
                "condition": r["Condition"],
                "city": r["City"],
                "status": r["Status"],
                "sellerId": r["SellerId"],
                "sellerName": r["SellerName"],
                "categoryId": r["CategoryId"],
                "categoryName": r["CategoryName"],
                "imageUrl": r["ImageUrl"],
                "addedAt": r["AddedAt"],
                "isAvailable": is_available,
            }
        )

    return jsonify(
        {
            "items": items,
            "itemCount": len(items),
            "availableCount": len(items) - unavailable_count,
            "unavailableCount": unavailable_count,
            "totalAmount": round(total_amount, 2),
        }
    )


@cart_bp.post("/<raw_id>")
@require_auth
def add_to_cart(raw_id: str):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    listing = db.execute(
        """
        SELECT l.ListingId, l.SellerId, l.Status, u.IsBanned
        FROM Listings l
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE l.ListingId = ?
        """,
        (listing_id,),
    ).fetchone()

    if not listing or listing["Status"] != "Active" or listing["IsBanned"]:
        return jsonify({"message": "İlan bulunamadı veya artık satışta değil."}), 404

    if int(listing["SellerId"]) == g.user["id"]:
        return jsonify({"message": "Kendi ilanınızı sepete ekleyemezsiniz."}), 400

    created = False
    try:
        db.execute(
            "INSERT INTO CartItems (UserId, ListingId) VALUES (?, ?)",
            (g.user["id"], listing_id),
        )
        db.commit()
        created = True
    except sqlite3.IntegrityError:
        db.rollback()

    return (
        jsonify(
            {
                "message": "İlan sepete eklendi." if created else "İlan zaten sepetinizde.",
                "listingId": listing_id,
                "inCart": True,
                "cartCount": _cart_count(db, g.user["id"]),
            }
        ),
        201 if created else 200,
    )


@cart_bp.delete("/<raw_id>")
@require_auth
def remove_from_cart(raw_id: str):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    db.execute(
        "DELETE FROM CartItems WHERE UserId = ? AND ListingId = ?",
        (g.user["id"], listing_id),
    )
    db.commit()
    return jsonify(
        {
            "message": "İlan sepetten çıkarıldı.",
            "listingId": listing_id,
            "inCart": False,
            "cartCount": _cart_count(db, g.user["id"]),
        }
    )


@cart_bp.delete("")
@cart_bp.delete("/")
@require_auth
def clear_cart():
    db = get_db()
    db.execute("DELETE FROM CartItems WHERE UserId = ?", (g.user["id"],))
    db.commit()
    return jsonify({"message": "Sepet temizlendi.", "cartCount": 0})


@cart_bp.post("/checkout")
@require_auth
def checkout():
    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_checkout(body)
    if errors:
        return jsonify({"message": "Ödeme bilgileri geçersiz.", "errors": errors}), 400

    db = get_db()
    rows = db.execute(
        """
        SELECT
            l.ListingId,
            l.Title,
            l.Price,
            l.Status,
            l.SellerId,
            l.CategoryId,
            c.Name AS CategoryName,
            u.FullName AS SellerName,
            u.IsBanned AS SellerBanned
        FROM CartItems ci
        INNER JOIN Listings l ON l.ListingId = ci.ListingId
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE ci.UserId = ?
        """,
        (g.user["id"],),
    ).fetchall()

    if not rows:
        return jsonify({"message": "Sepetiniz boş. Ödeme yapmadan önce ürün ekleyin."}), 400

    unavailable = [
        r["ListingId"]
        for r in rows
        if r["Status"] != "Active" or r["SellerBanned"] or int(r["SellerId"]) == g.user["id"]
    ]
    if unavailable:
        return (
            jsonify(
                {
                    "message": "Sepetinizdeki bazı ilanlar artık satışta değil. Lütfen sepetinizi güncelleyin.",
                    "unavailableIds": unavailable,
                }
            ),
            409,
        )

    # Toplam tutar her zaman sunucu tarafında veritabanı fiyatlarından hesaplanır
    total_amount = round(sum(float(r["Price"]) for r in rows), 2)

    if cleaned["simulateResult"] == "fail":
        cur = db.execute(
            "INSERT INTO Orders (BuyerId, TotalAmount, PaymentStatus) VALUES (?, ?, 'Failed')",
            (g.user["id"], total_amount),
        )
        db.commit()
        return (
            jsonify(
                {
                    "message": "Simüle ödeme reddedildi. Kart bilgilerinizi kontrol edip tekrar deneyin.",
                    "orderId": int(cur.lastrowid),
                    "totalAmount": total_amount,
                    "paymentStatus": "Failed",
                }
            ),
            402,
        )

    purchased_items = []
    with db:
        cur = db.execute(
            "INSERT INTO Orders (BuyerId, TotalAmount, PaymentStatus) VALUES (?, ?, 'Paid')",
            (g.user["id"], total_amount),
        )
        order_id = int(cur.lastrowid)

        for r in rows:
            db.execute(
                """
                INSERT INTO OrderItems (OrderId, ListingId, SellerId, CategoryId, PriceAtSale)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, r["ListingId"], r["SellerId"], r["CategoryId"], float(r["Price"])),
            )
            db.execute(
                "UPDATE Listings SET Status = 'Sold', UpdatedAt = datetime('now') WHERE ListingId = ?",
                (r["ListingId"],),
            )
            # Satılan ilan tüm kullanıcıların sepetinden temizlenir
            db.execute("DELETE FROM CartItems WHERE ListingId = ?", (r["ListingId"],))
            purchased_items.append(
                {
                    "listingId": r["ListingId"],
                    "title": r["Title"],
                    "categoryName": r["CategoryName"],
                    "sellerName": r["SellerName"],
                    "priceAtSale": float(r["Price"]),
                }
            )

    return (
        jsonify(
            {
                "message": "Simüle ödeme başarıyla tamamlandı! Siparişiniz oluşturuldu.",
                "orderId": order_id,
                "totalAmount": total_amount,
                "paymentStatus": "Paid",
                "cardLast4": cleaned["cardLast4"],
                "items": purchased_items,
            }
        ),
        201,
    )


@orders_bp.get("")
@orders_bp.get("/")
@require_auth
def list_my_orders():
    db = get_db()
    order_rows = db.execute(
        """
        SELECT OrderId, TotalAmount, PaymentStatus, CreatedAt
        FROM Orders
        WHERE BuyerId = ?
        ORDER BY CreatedAt DESC, OrderId DESC
        """,
        (g.user["id"],),
    ).fetchall()

    orders = []
    for o in order_rows:
        item_rows = db.execute(
            """
            SELECT
                oi.OrderItemId,
                oi.ListingId,
                oi.PriceAtSale,
                l.Title,
                c.Name AS CategoryName,
                u.FullName AS SellerName
            FROM OrderItems oi
            INNER JOIN Listings l ON l.ListingId = oi.ListingId
            INNER JOIN Categories c ON c.CategoryId = oi.CategoryId
            INNER JOIN Users u ON u.UserId = oi.SellerId
            WHERE oi.OrderId = ?
            """,
            (o["OrderId"],),
        ).fetchall()
        orders.append(
            {
                "orderId": o["OrderId"],
                "totalAmount": float(o["TotalAmount"]),
                "paymentStatus": o["PaymentStatus"],
                "createdAt": o["CreatedAt"],
                "items": [
                    {
                        "orderItemId": i["OrderItemId"],
                        "listingId": i["ListingId"],
                        "title": i["Title"],
                        "categoryName": i["CategoryName"],
                        "sellerName": i["SellerName"],
                        "priceAtSale": float(i["PriceAtSale"]),
                    }
                    for i in item_rows
                ],
            }
        )

    return jsonify({"orders": orders, "total": len(orders)})
