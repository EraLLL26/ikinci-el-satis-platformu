# Sepet, simule odeme ve siparis gecmisi API'si
import sqlite3
from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_auth
from ..db import get_db
from ..validators import parse_positive_int, validate_checkout

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")
orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


def get_cart_count(db, user_id):
    row = db.execute(
        """
        SELECT COUNT(*) AS Cnt
        FROM CartItems ci
        JOIN Listings l ON l.ListingId = ci.ListingId
        JOIN Users u ON u.UserId = l.SellerId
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
            ci.CartItemId, ci.AddedAt, l.ListingId, l.Title, l.Price, l.Condition,
            l.City, l.Status, l.SellerId, u.FullName AS SellerName, u.IsBanned AS SellerBanned,
            c.CategoryId, c.Name AS CategoryName,
            (SELECT li.ImageUrl FROM ListingImages li WHERE li.ListingId = l.ListingId ORDER BY li.SortOrder ASC LIMIT 1) AS ImageUrl
        FROM CartItems ci
        JOIN Listings l ON l.ListingId = ci.ListingId
        JOIN Categories c ON c.CategoryId = l.CategoryId
        JOIN Users u ON u.UserId = l.SellerId
        WHERE ci.UserId = ?
        ORDER BY ci.AddedAt DESC
        """,
        (g.user["id"],),
    ).fetchall()

    items = []
    toplam = 0.0
    uygun_degil = 0

    for r in rows:
        satista_mi = (r["Status"] == "Active") and (not r["SellerBanned"]) and (r["SellerId"] != g.user["id"])
        fiyat = float(r["Price"])
        if satista_mi:
            toplam += fiyat
        else:
            uygun_degil += 1

        items.append({
            "cartItemId": r["CartItemId"],
            "id": r["ListingId"],
            "title": r["Title"],
            "price": fiyat,
            "condition": r["Condition"],
            "city": r["City"],
            "status": r["Status"],
            "sellerId": r["SellerId"],
            "sellerName": r["SellerName"],
            "categoryId": r["CategoryId"],
            "categoryName": r["CategoryName"],
            "imageUrl": r["ImageUrl"],
            "addedAt": r["AddedAt"],
            "isAvailable": satista_mi,
        })

    return jsonify({
        "items": items,
        "itemCount": len(items),
        "availableCount": len(items) - uygun_degil,
        "unavailableCount": uygun_degil,
        "totalAmount": round(toplam, 2),
    })


@cart_bp.post("/<raw_id>")
@require_auth
def add_to_cart(raw_id):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    ilan = db.execute(
        """
        SELECT l.ListingId, l.SellerId, l.Status, u.IsBanned
        FROM Listings l
        JOIN Users u ON u.UserId = l.SellerId
        WHERE l.ListingId = ?
        """,
        (listing_id,),
    ).fetchone()

    if not ilan or ilan["Status"] != "Active" or ilan["IsBanned"]:
        return jsonify({"message": "İlan bulunamadı veya artık satışta değil."}), 404

    if int(ilan["SellerId"]) == g.user["id"]:
        return jsonify({"message": "Kendi ilanınızı sepete ekleyemezsiniz."}), 400

    yeni_eklendi = False
    try:
        db.execute("INSERT INTO CartItems (UserId, ListingId) VALUES (?, ?)", (g.user["id"], listing_id))
        db.commit()
        yeni_eklendi = True
    except sqlite3.IntegrityError:
        db.rollback()

    return jsonify({
        "message": "İlan sepete eklendi." if yeni_eklendi else "İlan zaten sepetinizde.",
        "listingId": listing_id,
        "inCart": True,
        "cartCount": get_cart_count(db, g.user["id"]),
    }), (201 if yeni_eklendi else 200)


@cart_bp.delete("/<raw_id>")
@require_auth
def remove_from_cart(raw_id):
    try:
        listing_id = parse_positive_int(raw_id)
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz ilan numarası."}), 400

    db = get_db()
    db.execute("DELETE FROM CartItems WHERE UserId = ? AND ListingId = ?", (g.user["id"], listing_id))
    db.commit()
    return jsonify({
        "message": "İlan sepetten çıkarıldı.",
        "listingId": listing_id,
        "inCart": False,
        "cartCount": get_cart_count(db, g.user["id"]),
    })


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
        SELECT l.ListingId, l.Title, l.Price, l.Status, l.SellerId, l.CategoryId,
               c.Name AS CategoryName, u.FullName AS SellerName, u.IsBanned AS SellerBanned
        FROM CartItems ci
        JOIN Listings l ON l.ListingId = ci.ListingId
        JOIN Categories c ON c.CategoryId = l.CategoryId
        JOIN Users u ON u.UserId = l.SellerId
        WHERE ci.UserId = ?
        """,
        (g.user["id"],),
    ).fetchall()

    if not rows:
        return jsonify({"message": "Sepetiniz boş. Ödeme yapmadan önce ürün ekleyin."}), 400

    # Sepette artik satista olmayan urun var mi kontrol et
    satista_olmayanlar = []
    for r in rows:
        if r["Status"] != "Active" or r["SellerBanned"] or int(r["SellerId"]) == g.user["id"]:
            satista_olmayanlar.append(r["ListingId"])

    if satista_olmayanlar:
        return jsonify({
            "message": "Sepetinizdeki bazı ilanlar artık satışta değil. Lütfen sepetinizi güncelleyin.",
            "unavailableIds": satista_olmayanlar,
        }), 409

    # Toplam tutar her zaman sunucu tarafinda veritabanindan hesaplanir
    toplam = round(sum(float(r["Price"]) for r in rows), 2)

    # Basarisiz odeme simulasyonu secildiyse
    if cleaned["simulateResult"] == "fail":
        cur = db.execute(
            "INSERT INTO Orders (BuyerId, TotalAmount, PaymentStatus) VALUES (?, ?, 'Failed')",
            (g.user["id"], toplam),
        )
        db.commit()
        return jsonify({
            "message": "Simüle ödeme reddedildi. Kart bilgilerinizi kontrol edip tekrar deneyin.",
            "orderId": int(cur.lastrowid),
            "totalAmount": toplam,
            "paymentStatus": "Failed",
        }), 402

    # Basarili odeme: siparisi kaydet, ilanlari 'Sold' yap ve sepeti temizle
    alinanlar = []
    cur = db.execute(
        "INSERT INTO Orders (BuyerId, TotalAmount, PaymentStatus) VALUES (?, ?, 'Paid')",
        (g.user["id"], toplam),
    )
    order_id = int(cur.lastrowid)

    for r in rows:
        db.execute(
            "INSERT INTO OrderItems (OrderId, ListingId, SellerId, CategoryId, PriceAtSale) VALUES (?, ?, ?, ?, ?)",
            (order_id, r["ListingId"], r["SellerId"], r["CategoryId"], float(r["Price"])),
        )
        db.execute(
            "UPDATE Listings SET Status = 'Sold', UpdatedAt = datetime('now') WHERE ListingId = ?",
            (r["ListingId"],),
        )
        db.execute("DELETE FROM CartItems WHERE ListingId = ?", (r["ListingId"],))
        alinanlar.append({
            "listingId": r["ListingId"],
            "title": r["Title"],
            "categoryName": r["CategoryName"],
            "sellerName": r["SellerName"],
            "priceAtSale": float(r["Price"]),
        })

    db.commit()
    return jsonify({
        "message": "Simüle ödeme başarıyla tamamlandı! Siparişiniz oluşturuldu.",
        "orderId": order_id,
        "totalAmount": toplam,
        "paymentStatus": "Paid",
        "cardLast4": cleaned["cardLast4"],
        "items": alinanlar,
    }), 201


@orders_bp.get("")
@orders_bp.get("/")
@require_auth
def list_my_orders():
    db = get_db()
    order_rows = db.execute(
        "SELECT OrderId, TotalAmount, PaymentStatus, CreatedAt FROM Orders WHERE BuyerId = ? ORDER BY CreatedAt DESC, OrderId DESC",
        (g.user["id"],),
    ).fetchall()

    orders = []
    for o in order_rows:
        item_rows = db.execute(
            """
            SELECT oi.OrderItemId, oi.ListingId, oi.PriceAtSale, l.Title,
                   c.Name AS CategoryName, u.FullName AS SellerName
            FROM OrderItems oi
            JOIN Listings l ON l.ListingId = oi.ListingId
            JOIN Categories c ON c.CategoryId = oi.CategoryId
            JOIN Users u ON u.UserId = oi.SellerId
            WHERE oi.OrderId = ?
            """,
            (o["OrderId"],),
        ).fetchall()

        urunler = []
        for i in item_rows:
            urunler.append({
                "orderItemId": i["OrderItemId"],
                "listingId": i["ListingId"],
                "title": i["Title"],
                "categoryName": i["CategoryName"],
                "sellerName": i["SellerName"],
                "priceAtSale": float(i["PriceAtSale"]),
            })

        orders.append({
            "orderId": o["OrderId"],
            "totalAmount": float(o["TotalAmount"]),
            "paymentStatus": o["PaymentStatus"],
            "createdAt": o["CreatedAt"],
            "items": urunler,
        })

    return jsonify({"orders": orders, "total": len(orders)})
