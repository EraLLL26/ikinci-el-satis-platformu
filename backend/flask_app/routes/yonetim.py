# Admin Paneli API'si (sadece Role='Admin' erisebilir)
import sqlite3
from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_admin
from ..db import get_db, tr_lower
from ..validators import (
    clean_str,
    parse_positive_int,
    validate_admin_user_update,
    validate_banned_word,
    validate_report_status,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def find_banned_words(text, banned_words):
    # Mesaj icinde gecen yasakli kelimeleri bulur
    kucuk = tr_lower(text)
    eslesenler = []
    for kelime in banned_words:
        if kelime and kelime in kucuk:
            eslesenler.append(kelime)
    return eslesenler


def rescan_messages(db):
    # Tum mesajlari guncel yasakli kelime listesine gore tarar
    kelimeler = [tr_lower(r["Word"]) for r in db.execute("SELECT Word FROM BannedWords").fetchall()]
    mesajlar = db.execute(
        """
        SELECT m.MessageId, m.ConversationId, m.SenderId, m.Body,
               u.FullName AS SenderName, u.Email AS SenderEmail, u.IsBanned AS SenderBanned
        FROM Messages m
        JOIN Users u ON u.UserId = m.SenderId
        ORDER BY m.SentAt DESC
        """
    ).fetchall()

    ihlaller = []
    for m in mesajlar:
        eslesen = find_banned_words(m["Body"], kelimeler)
        bayrak = 1 if eslesen else 0
        db.execute("UPDATE Messages SET IsFlagged = ? WHERE MessageId = ?", (bayrak, m["MessageId"]))
        if eslesen:
            ihlaller.append({
                "messageId": m["MessageId"],
                "conversationId": m["ConversationId"],
                "senderId": m["SenderId"],
                "senderName": m["SenderName"],
                "senderEmail": m["SenderEmail"],
                "senderBanned": bool(m["SenderBanned"]),
                "body": m["Body"],
                "matchedWords": eslesen,
            })

    db.commit()
    return len(ihlaller), ihlaller


@admin_bp.get("/overview")
@require_admin
def overview():
    db = get_db()
    ciro = db.execute("SELECT COALESCE(SUM(TotalAmount), 0) FROM Orders WHERE PaymentStatus = 'Paid'").fetchone()[0]
    return jsonify({
        "totalUsers": db.execute("SELECT COUNT(*) FROM Users").fetchone()[0],
        "bannedUsers": db.execute("SELECT COUNT(*) FROM Users WHERE IsBanned = 1").fetchone()[0],
        "activeListings": db.execute("SELECT COUNT(*) FROM Listings WHERE Status = 'Active'").fetchone()[0],
        "soldListings": db.execute("SELECT COUNT(*) FROM Listings WHERE Status = 'Sold'").fetchone()[0],
        "paidOrders": db.execute("SELECT COUNT(*) FROM Orders WHERE PaymentStatus = 'Paid'").fetchone()[0],
        "totalRevenue": round(float(ciro), 2),
        "openReports": db.execute("SELECT COUNT(*) FROM Reports WHERE Status = 'Open'").fetchone()[0],
        "flaggedMessages": db.execute("SELECT COUNT(*) FROM Messages WHERE IsFlagged = 1").fetchone()[0],
        "bannedWordsCount": db.execute("SELECT COUNT(*) FROM BannedWords").fetchone()[0],
    })


@admin_bp.get("/users")
@require_admin
def list_users():
    db = get_db()
    aranan = tr_lower(clean_str(request.args.get("q")))
    rows = db.execute(
        """
        SELECT u.UserId, u.FullName, u.Email, u.Phone, u.City, u.Role, u.IsBanned, u.BanReason, u.CreatedAt,
               (SELECT COUNT(*) FROM Listings l WHERE l.SellerId = u.UserId) AS ListingCount,
               (SELECT COUNT(*) FROM Orders o WHERE o.BuyerId = u.UserId AND o.PaymentStatus = 'Paid') AS OrderCount
        FROM Users u
        ORDER BY u.UserId ASC
        """
    ).fetchall()

    users = []
    for r in rows:
        if aranan and aranan not in tr_lower(r["FullName"]) and aranan not in tr_lower(r["Email"]):
            continue
        users.append({
            "id": r["UserId"],
            "fullName": r["FullName"],
            "email": r["Email"],
            "phone": r["Phone"],
            "city": r["City"],
            "role": r["Role"],
            "isBanned": bool(r["IsBanned"]),
            "banReason": r["BanReason"],
            "createdAt": r["CreatedAt"],
            "listingCount": r["ListingCount"],
            "orderCount": r["OrderCount"],
        })

    return jsonify({"users": users, "total": len(users)})


@admin_bp.put("/users/<raw_id>")
@require_admin
def update_user(raw_id):
    try:
        user_id = parse_positive_int(raw_id)
        if user_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz kullanıcı kimliği."}), 400

    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_admin_user_update(body)
    if errors:
        return jsonify({"message": "Kullanıcı güncelleme verisi geçersiz.", "errors": errors}), 400

    db = get_db()
    hedef = db.execute("SELECT UserId FROM Users WHERE UserId = ?", (user_id,)).fetchone()
    if not hedef:
        return jsonify({"message": "Kullanıcı bulunamadı."}), 404

    # Yonetici kendi hesabini engelleyemez veya rolunu dusuremez
    if user_id == g.user["id"]:
        if cleaned.get("isBanned") is True:
            return jsonify({"message": "Kendi yönetici hesabınızı engelleyemezsiniz."}), 400
        if "role" in cleaned and cleaned["role"] != "Admin":
            return jsonify({"message": "Kendi yönetici rolünüzü kaldıramazsınız."}), 400

    alanlar = []
    degerler = []
    if "fullName" in cleaned:
        alanlar.append("FullName = ?")
        degerler.append(cleaned["fullName"])
    if "city" in cleaned:
        alanlar.append("City = ?")
        degerler.append(cleaned["city"])
    if "role" in cleaned:
        alanlar.append("Role = ?")
        degerler.append(cleaned["role"])
    if "isBanned" in cleaned:
        alanlar.append("IsBanned = ?")
        degerler.append(1 if cleaned["isBanned"] else 0)
        if not cleaned["isBanned"] and "banReason" not in cleaned:
            alanlar.append("BanReason = NULL")
    if "banReason" in cleaned:
        alanlar.append("BanReason = ?")
        degerler.append(cleaned["banReason"])

    degerler.append(user_id)
    db.execute(f"UPDATE Users SET {', '.join(alanlar)} WHERE UserId = ?", degerler)
    db.commit()

    u = db.execute(
        "SELECT UserId, FullName, Email, City, Role, IsBanned, BanReason FROM Users WHERE UserId = ?",
        (user_id,),
    ).fetchone()
    return jsonify({
        "message": "Kullanıcı bilgileri güncellendi.",
        "user": {
            "id": u["UserId"],
            "fullName": u["FullName"],
            "email": u["Email"],
            "city": u["City"],
            "role": u["Role"],
            "isBanned": bool(u["IsBanned"]),
            "banReason": u["BanReason"],
        },
    })


@admin_bp.get("/reports/category-sales")
@require_admin
def category_sales_report():
    db = get_db()
    rows = db.execute(
        """
        SELECT c.CategoryId, c.Name AS CategoryName,
               COUNT(oi.OrderItemId) AS SoldCount,
               COALESCE(SUM(oi.PriceAtSale), 0) AS TotalRevenue,
               COALESCE(AVG(oi.PriceAtSale), 0) AS AvgPrice,
               MAX(o.CreatedAt) AS LastSaleAt
        FROM Categories c
        LEFT JOIN OrderItems oi ON oi.CategoryId = c.CategoryId
        LEFT JOIN Orders o ON o.OrderId = oi.OrderId AND o.PaymentStatus = 'Paid'
        GROUP BY c.CategoryId, c.Name
        ORDER BY TotalRevenue DESC, SoldCount DESC, c.CategoryId ASC
        """
    ).fetchall()

    recent_rows = db.execute(
        """
        SELECT oi.OrderItemId, oi.OrderId, oi.PriceAtSale, l.Title, c.Name AS CategoryName,
               seller.FullName AS SellerName, buyer.FullName AS BuyerName, o.CreatedAt
        FROM OrderItems oi
        JOIN Orders o ON o.OrderId = oi.OrderId AND o.PaymentStatus = 'Paid'
        JOIN Listings l ON l.ListingId = oi.ListingId
        JOIN Categories c ON c.CategoryId = oi.CategoryId
        JOIN Users seller ON seller.UserId = oi.SellerId
        JOIN Users buyer ON buyer.UserId = o.BuyerId
        ORDER BY o.CreatedAt DESC, oi.OrderItemId DESC
        LIMIT 25
        """
    ).fetchall()

    categories = []
    for r in rows:
        categories.append({
            "categoryId": r["CategoryId"],
            "categoryName": r["CategoryName"],
            "soldCount": int(r["SoldCount"]),
            "totalRevenue": round(float(r["TotalRevenue"]), 2),
            "avgPrice": round(float(r["AvgPrice"]), 2),
            "lastSaleAt": r["LastSaleAt"],
        })

    recent = []
    for r in recent_rows:
        recent.append({
            "orderItemId": r["OrderItemId"],
            "orderId": r["OrderId"],
            "title": r["Title"],
            "categoryName": r["CategoryName"],
            "sellerName": r["SellerName"],
            "buyerName": r["BuyerName"],
            "priceAtSale": float(r["PriceAtSale"]),
            "soldAt": r["CreatedAt"],
        })

    return jsonify({
        "categories": categories,
        "totalSold": sum(c["soldCount"] for c in categories),
        "totalRevenue": round(sum(c["totalRevenue"] for c in categories), 2),
        "recentSales": recent,
    })


@admin_bp.get("/banned-words")
@require_admin
def list_banned_words():
    rows = get_db().execute("SELECT WordId, Word FROM BannedWords ORDER BY Word ASC").fetchall()
    return jsonify({"words": [{"id": r["WordId"], "word": r["Word"]} for r in rows]})


@admin_bp.post("/banned-words")
@require_admin
def add_banned_word():
    body = request.get_json(silent=True) or {}
    errors, word = validate_banned_word(body)
    if errors:
        return jsonify({"message": "Yasaklı kelime geçersiz.", "errors": errors}), 400

    kelime = tr_lower(word)
    db = get_db()
    try:
        cur = db.execute("INSERT INTO BannedWords (Word) VALUES (?)", (kelime,))
        db.commit()
        word_id = int(cur.lastrowid)
    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify({"message": "Bu yasaklı kelime zaten listede mevcut."}), 409

    flagged_count, _ = rescan_messages(db)
    return jsonify({
        "message": "Yasaklı kelime eklendi ve mesajlar yeniden tarandı.",
        "word": {"id": word_id, "word": kelime},
        "flaggedMessagesCount": flagged_count,
    }), 201


@admin_bp.delete("/banned-words/<raw_id>")
@require_admin
def delete_banned_word(raw_id):
    try:
        word_id = parse_positive_int(raw_id)
        if word_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz kelime kimliği."}), 400

    db = get_db()
    cur = db.execute("DELETE FROM BannedWords WHERE WordId = ?", (word_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"message": "Yasaklı kelime bulunamadı."}), 404

    flagged_count, _ = rescan_messages(db)
    return jsonify({"message": "Yasaklı kelime silindi.", "flaggedMessagesCount": flagged_count})


@admin_bp.get("/conversations")
@require_admin
def list_conversations():
    db = get_db()
    kelimeler = [tr_lower(r["Word"]) for r in db.execute("SELECT Word FROM BannedWords").fetchall()]
    conv_rows = db.execute(
        """
        SELECT c.ConversationId, c.ListingId, l.Title AS ListingTitle,
               c.BuyerId, b.FullName AS BuyerName, c.SellerId, s.FullName AS SellerName, c.CreatedAt
        FROM Conversations c
        JOIN Listings l ON l.ListingId = c.ListingId
        JOIN Users b ON b.UserId = c.BuyerId
        JOIN Users s ON s.UserId = c.SellerId
        ORDER BY c.ConversationId DESC
        """
    ).fetchall()

    conversations = []
    for c in conv_rows:
        msg_rows = db.execute(
            """
            SELECT m.MessageId, m.SenderId, u.FullName AS SenderName, u.IsBanned AS SenderBanned,
                   m.Body, m.IsFlagged, m.SentAt
            FROM Messages m
            JOIN Users u ON u.UserId = m.SenderId
            WHERE m.ConversationId = ?
            ORDER BY m.SentAt ASC, m.MessageId ASC
            """,
            (c["ConversationId"],),
        ).fetchall()

        mesajlar = []
        ihlal_sayisi = 0
        for m in msg_rows:
            eslesen = find_banned_words(m["Body"], kelimeler)
            ihlalli = bool(m["IsFlagged"]) or bool(eslesen)
            if ihlalli:
                ihlal_sayisi += 1
            mesajlar.append({
                "messageId": m["MessageId"],
                "senderId": m["SenderId"],
                "senderName": m["SenderName"],
                "senderBanned": bool(m["SenderBanned"]),
                "body": m["Body"],
                "isFlagged": ihlalli,
                "matchedWords": eslesen,
                "sentAt": m["SentAt"],
            })

        conversations.append({
            "conversationId": c["ConversationId"],
            "listingId": c["ListingId"],
            "listingTitle": c["ListingTitle"],
            "buyerId": c["BuyerId"],
            "buyerName": c["BuyerName"],
            "sellerId": c["SellerId"],
            "sellerName": c["SellerName"],
            "createdAt": c["CreatedAt"],
            "flaggedCount": ihlal_sayisi,
            "messages": mesajlar,
        })

    return jsonify({"conversations": conversations, "total": len(conversations)})


@admin_bp.post("/conversations/scan")
@require_admin
def scan_conversations():
    flagged_count, violations = rescan_messages(get_db())
    return jsonify({
        "message": f"Yasaklı kelime taraması tamamlandı. {flagged_count} ihlalli mesaj tespit edildi.",
        "flaggedCount": flagged_count,
        "violations": violations,
    })


@admin_bp.get("/complaints")
@require_admin
def list_complaints():
    rows = get_db().execute(
        """
        SELECT r.ReportId, r.Reason, r.Status, r.CreatedAt, r.ReporterId, rep.FullName AS ReporterName,
               r.ReportedUserId, ru.FullName AS ReportedUserName, ru.IsBanned AS ReportedUserBanned,
               r.ReportedListingId, l.Title AS ReportedListingTitle
        FROM Reports r
        JOIN Users rep ON rep.UserId = r.ReporterId
        LEFT JOIN Users ru ON ru.UserId = r.ReportedUserId
        LEFT JOIN Listings l ON l.ListingId = r.ReportedListingId
        ORDER BY CASE WHEN r.Status = 'Open' THEN 0 ELSE 1 END, r.CreatedAt DESC
        """
    ).fetchall()

    complaints = []
    for r in rows:
        complaints.append({
            "reportId": r["ReportId"],
            "reason": r["Reason"],
            "status": r["Status"],
            "createdAt": r["CreatedAt"],
            "reporterId": r["ReporterId"],
            "reporterName": r["ReporterName"],
            "reportedUserId": r["ReportedUserId"],
            "reportedUserName": r["ReportedUserName"],
            "reportedUserBanned": bool(r["ReportedUserBanned"]) if r["ReportedUserId"] else False,
            "reportedListingId": r["ReportedListingId"],
            "reportedListingTitle": r["ReportedListingTitle"],
        })

    return jsonify({"complaints": complaints})


@admin_bp.put("/complaints/<raw_id>")
@require_admin
def update_complaint_status(raw_id):
    try:
        report_id = parse_positive_int(raw_id)
        if report_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz şikayet kimliği."}), 400

    body = request.get_json(silent=True) or {}
    errors, status = validate_report_status(body)
    if errors:
        return jsonify({"message": "Şikayet durumu geçersiz.", "errors": errors}), 400

    db = get_db()
    cur = db.execute("UPDATE Reports SET Status = ? WHERE ReportId = ?", (status, report_id))
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"message": "Şikayet kaydı bulunamadı."}), 404

    return jsonify({"message": "Şikayet durumu güncellendi.", "reportId": report_id, "status": status})


@admin_bp.get("/popular-listings")
@require_admin
def popular_listings():
    rows = get_db().execute(
        """
        SELECT l.ListingId, l.Title, l.Price, l.Status, l.City, l.ViewCount,
               c.Name AS CategoryName, u.FullName AS SellerName, COUNT(f.UserId) AS FavoriteCount
        FROM Listings l
        JOIN Categories c ON c.CategoryId = l.CategoryId
        JOIN Users u ON u.UserId = l.SellerId
        LEFT JOIN Favorites f ON f.ListingId = l.ListingId
        GROUP BY l.ListingId
        ORDER BY FavoriteCount DESC, l.ViewCount DESC
        LIMIT 20
        """
    ).fetchall()

    listings = []
    for r in rows:
        listings.append({
            "id": r["ListingId"],
            "title": r["Title"],
            "price": float(r["Price"]),
            "status": r["Status"],
            "city": r["City"],
            "viewCount": r["ViewCount"],
            "categoryName": r["CategoryName"],
            "sellerName": r["SellerName"],
            "favoriteCount": int(r["FavoriteCount"]),
        })

    return jsonify({"listings": listings})
