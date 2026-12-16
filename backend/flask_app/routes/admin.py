"""Yönetici (Admin) Paneli API'si (/api/admin/*) — Yalnızca Role='Admin' erişebilir."""

from __future__ import annotations

import sqlite3
from typing import Any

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


def _find_matched_words(text: str, words: list[str]) -> list[str]:
    lowered = tr_lower(text)
    return [w for w in words if w and w in lowered]


def _rescan_messages(db: sqlite3.Connection) -> tuple[int, list[dict[str, Any]]]:
    """Tüm mesajları güncel BannedWords listesine göre tarar ve IsFlagged alanını günceller."""
    words = [tr_lower(r["Word"]) for r in db.execute("SELECT Word FROM BannedWords").fetchall()]
    rows = db.execute(
        """
        SELECT m.MessageId, m.ConversationId, m.SenderId, m.Body, u.FullName AS SenderName, u.Email AS SenderEmail, u.IsBanned AS SenderBanned
        FROM Messages m
        INNER JOIN Users u ON u.UserId = m.SenderId
        ORDER BY m.SentAt DESC
        """
    ).fetchall()

    flagged_list: list[dict[str, Any]] = []
    for r in rows:
        matched = _find_matched_words(r["Body"], words)
        flag = 1 if matched else 0
        db.execute("UPDATE Messages SET IsFlagged = ? WHERE MessageId = ?", (flag, r["MessageId"]))
        if matched:
            flagged_list.append(
                {
                    "messageId": r["MessageId"],
                    "conversationId": r["ConversationId"],
                    "senderId": r["SenderId"],
                    "senderName": r["SenderName"],
                    "senderEmail": r["SenderEmail"],
                    "senderBanned": bool(r["SenderBanned"]),
                    "body": r["Body"],
                    "matchedWords": matched,
                }
            )
    db.commit()
    return len(flagged_list), flagged_list


@admin_bp.get("/overview")
@require_admin
def overview():
    db = get_db()
    stats = {
        "totalUsers": db.execute("SELECT COUNT(*) FROM Users").fetchone()[0],
        "bannedUsers": db.execute("SELECT COUNT(*) FROM Users WHERE IsBanned = 1").fetchone()[0],
        "activeListings": db.execute("SELECT COUNT(*) FROM Listings WHERE Status = 'Active'").fetchone()[0],
        "soldListings": db.execute("SELECT COUNT(*) FROM Listings WHERE Status = 'Sold'").fetchone()[0],
        "paidOrders": db.execute("SELECT COUNT(*) FROM Orders WHERE PaymentStatus = 'Paid'").fetchone()[0],
        "totalRevenue": round(
            float(
                db.execute(
                    "SELECT COALESCE(SUM(TotalAmount), 0) FROM Orders WHERE PaymentStatus = 'Paid'"
                ).fetchone()[0]
            ),
            2,
        ),
        "openReports": db.execute("SELECT COUNT(*) FROM Reports WHERE Status = 'Open'").fetchone()[0],
        "flaggedMessages": db.execute("SELECT COUNT(*) FROM Messages WHERE IsFlagged = 1").fetchone()[0],
        "bannedWordsCount": db.execute("SELECT COUNT(*) FROM BannedWords").fetchone()[0],
    }
    return jsonify(stats)


@admin_bp.get("/users")
@require_admin
def list_users():
    db = get_db()
    q = clean_str(request.args.get("q"))
    rows = db.execute(
        """
        SELECT
            u.UserId,
            u.FullName,
            u.Email,
            u.Phone,
            u.City,
            u.Role,
            u.IsBanned,
            u.BanReason,
            u.CreatedAt,
            (SELECT COUNT(*) FROM Listings l WHERE l.SellerId = u.UserId) AS ListingCount,
            (SELECT COUNT(*) FROM Orders o WHERE o.BuyerId = u.UserId AND o.PaymentStatus = 'Paid') AS OrderCount
        FROM Users u
        ORDER BY u.UserId ASC
        """
    ).fetchall()

    q_lower = tr_lower(q)
    users = []
    for r in rows:
        if q_lower and q_lower not in tr_lower(r["FullName"]) and q_lower not in tr_lower(r["Email"]):
            continue
        users.append(
            {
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
            }
        )

    return jsonify({"users": users, "total": len(users)})


@admin_bp.put("/users/<raw_id>")
@require_admin
def update_user(raw_id: str):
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
    target = db.execute("SELECT UserId, Role, IsBanned FROM Users WHERE UserId = ?", (user_id,)).fetchone()
    if not target:
        return jsonify({"message": "Kullanıcı bulunamadı."}), 404

    if user_id == g.user["id"]:
        if cleaned.get("isBanned") is True:
            return jsonify({"message": "Kendi yönetici hesabınızı engelleyemezsiniz."}), 400
        if "role" in cleaned and cleaned["role"] != "Admin":
            return jsonify({"message": "Kendi yönetici rolünüzü kaldıramazsınız."}), 400

    sets: list[str] = []
    params: list[Any] = []
    if "fullName" in cleaned:
        sets.append("FullName = ?")
        params.append(cleaned["fullName"])
    if "city" in cleaned:
        sets.append("City = ?")
        params.append(cleaned["city"])
    if "role" in cleaned:
        sets.append("Role = ?")
        params.append(cleaned["role"])
    if "isBanned" in cleaned:
        sets.append("IsBanned = ?")
        params.append(1 if cleaned["isBanned"] else 0)
        if not cleaned["isBanned"] and "banReason" not in cleaned:
            sets.append("BanReason = NULL")
    if "banReason" in cleaned:
        sets.append("BanReason = ?")
        params.append(cleaned["banReason"])

    params.append(user_id)
    db.execute(f"UPDATE Users SET {', '.join(sets)} WHERE UserId = ?", params)
    db.commit()

    updated = db.execute(
        "SELECT UserId, FullName, Email, City, Role, IsBanned, BanReason FROM Users WHERE UserId = ?",
        (user_id,),
    ).fetchone()
    return jsonify(
        {
            "message": "Kullanıcı bilgileri güncellendi.",
            "user": {
                "id": updated["UserId"],
                "fullName": updated["FullName"],
                "email": updated["Email"],
                "city": updated["City"],
                "role": updated["Role"],
                "isBanned": bool(updated["IsBanned"]),
                "banReason": updated["BanReason"],
            },
        }
    )


@admin_bp.get("/reports/category-sales")
@require_admin
def category_sales_report():
    """Hangi kategoriden kaç adet ve ne kadarlık satış yapıldı raporu."""
    db = get_db()
    rows = db.execute(
        """
        SELECT
            c.CategoryId,
            c.Name AS CategoryName,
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
        SELECT
            oi.OrderItemId,
            oi.OrderId,
            oi.PriceAtSale,
            l.Title,
            c.Name AS CategoryName,
            seller.FullName AS SellerName,
            buyer.FullName AS BuyerName,
            o.CreatedAt
        FROM OrderItems oi
        INNER JOIN Orders o ON o.OrderId = oi.OrderId AND o.PaymentStatus = 'Paid'
        INNER JOIN Listings l ON l.ListingId = oi.ListingId
        INNER JOIN Categories c ON c.CategoryId = oi.CategoryId
        INNER JOIN Users seller ON seller.UserId = oi.SellerId
        INNER JOIN Users buyer ON buyer.UserId = o.BuyerId
        ORDER BY o.CreatedAt DESC, oi.OrderItemId DESC
        LIMIT 25
        """
    ).fetchall()

    categories = [
        {
            "categoryId": r["CategoryId"],
            "categoryName": r["CategoryName"],
            "soldCount": int(r["SoldCount"]),
            "totalRevenue": round(float(r["TotalRevenue"]), 2),
            "avgPrice": round(float(r["AvgPrice"]), 2),
            "lastSaleAt": r["LastSaleAt"],
        }
        for r in rows
    ]
    total_revenue = round(sum(c["totalRevenue"] for c in categories), 2)
    total_sold = sum(c["soldCount"] for c in categories)

    return jsonify(
        {
            "categories": categories,
            "totalSold": total_sold,
            "totalRevenue": total_revenue,
            "recentSales": [
                {
                    "orderItemId": r["OrderItemId"],
                    "orderId": r["OrderId"],
                    "title": r["Title"],
                    "categoryName": r["CategoryName"],
                    "sellerName": r["SellerName"],
                    "buyerName": r["BuyerName"],
                    "priceAtSale": float(r["PriceAtSale"]),
                    "soldAt": r["CreatedAt"],
                }
                for r in recent_rows
            ],
        }
    )


@admin_bp.get("/banned-words")
@require_admin
def list_banned_words():
    db = get_db()
    rows = db.execute("SELECT WordId, Word FROM BannedWords ORDER BY Word ASC").fetchall()
    return jsonify({"words": [{"id": r["WordId"], "word": r["Word"]} for r in rows]})


@admin_bp.post("/banned-words")
@require_admin
def add_banned_word():
    body = request.get_json(silent=True) or {}
    errors, word = validate_banned_word(body)
    if errors:
        return jsonify({"message": "Yasaklı kelime geçersiz.", "errors": errors}), 400

    normalized = tr_lower(word)
    db = get_db()
    try:
        cur = db.execute("INSERT INTO BannedWords (Word) VALUES (?)", (normalized,))
        db.commit()
        word_id = int(cur.lastrowid)
    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify({"message": "Bu yasaklı kelime zaten listede mevcut."}), 409

    flagged_count, _ = _rescan_messages(db)
    return (
        jsonify(
            {
                "message": "Yasaklı kelime eklendi ve mesajlar yeniden tarandı.",
                "word": {"id": word_id, "word": normalized},
                "flaggedMessagesCount": flagged_count,
            }
        ),
        201,
    )


@admin_bp.delete("/banned-words/<raw_id>")
@require_admin
def delete_banned_word(raw_id: str):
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

    flagged_count, _ = _rescan_messages(db)
    return jsonify(
        {
            "message": "Yasaklı kelime silindi.",
            "flaggedMessagesCount": flagged_count,
        }
    )


@admin_bp.get("/conversations")
@require_admin
def list_conversations():
    """Kullanıcı sohbetlerini ve yasaklı kelime eşleşmelerini listeler."""
    db = get_db()
    words = [tr_lower(r["Word"]) for r in db.execute("SELECT Word FROM BannedWords").fetchall()]
    conv_rows = db.execute(
        """
        SELECT
            c.ConversationId,
            c.ListingId,
            l.Title AS ListingTitle,
            c.BuyerId,
            b.FullName AS BuyerName,
            c.SellerId,
            s.FullName AS SellerName,
            c.CreatedAt
        FROM Conversations c
        INNER JOIN Listings l ON l.ListingId = c.ListingId
        INNER JOIN Users b ON b.UserId = c.BuyerId
        INNER JOIN Users s ON s.UserId = c.SellerId
        ORDER BY c.ConversationId DESC
        """
    ).fetchall()

    conversations = []
    for c in conv_rows:
        msg_rows = db.execute(
            """
            SELECT
                m.MessageId,
                m.SenderId,
                u.FullName AS SenderName,
                u.IsBanned AS SenderBanned,
                m.Body,
                m.IsFlagged,
                m.SentAt
            FROM Messages m
            INNER JOIN Users u ON u.UserId = m.SenderId
            WHERE m.ConversationId = ?
            ORDER BY m.SentAt ASC, m.MessageId ASC
            """,
            (c["ConversationId"],),
        ).fetchall()

        messages = []
        flagged_in_conv = 0
        for m in msg_rows:
            matched = _find_matched_words(m["Body"], words)
            is_flagged = bool(m["IsFlagged"]) or bool(matched)
            if is_flagged:
                flagged_in_conv += 1
            messages.append(
                {
                    "messageId": m["MessageId"],
                    "senderId": m["SenderId"],
                    "senderName": m["SenderName"],
                    "senderBanned": bool(m["SenderBanned"]),
                    "body": m["Body"],
                    "isFlagged": is_flagged,
                    "matchedWords": matched,
                    "sentAt": m["SentAt"],
                }
            )

        conversations.append(
            {
                "conversationId": c["ConversationId"],
                "listingId": c["ListingId"],
                "listingTitle": c["ListingTitle"],
                "buyerId": c["BuyerId"],
                "buyerName": c["BuyerName"],
                "sellerId": c["SellerId"],
                "sellerName": c["SellerName"],
                "createdAt": c["CreatedAt"],
                "flaggedCount": flagged_in_conv,
                "messages": messages,
            }
        )

    return jsonify({"conversations": conversations, "total": len(conversations)})


@admin_bp.post("/conversations/scan")
@require_admin
def scan_conversations():
    """Tüm sohbet mesajlarında yasaklı kelime analizi yapar."""
    db = get_db()
    flagged_count, flagged = _rescan_messages(db)
    return jsonify(
        {
            "message": f"Yasaklı kelime taraması tamamlandı. {flagged_count} ihlalli mesaj tespit edildi.",
            "flaggedCount": flagged_count,
            "violations": flagged,
        }
    )


@admin_bp.get("/complaints")
@require_admin
def list_complaints():
    """Raporlanan ilan ve satıcıları listeler."""
    db = get_db()
    rows = db.execute(
        """
        SELECT
            r.ReportId,
            r.Reason,
            r.Status,
            r.CreatedAt,
            r.ReporterId,
            rep.FullName AS ReporterName,
            r.ReportedUserId,
            ru.FullName AS ReportedUserName,
            ru.IsBanned AS ReportedUserBanned,
            r.ReportedListingId,
            l.Title AS ReportedListingTitle
        FROM Reports r
        INNER JOIN Users rep ON rep.UserId = r.ReporterId
        LEFT JOIN Users ru ON ru.UserId = r.ReportedUserId
        LEFT JOIN Listings l ON l.ListingId = r.ReportedListingId
        ORDER BY CASE WHEN r.Status = 'Open' THEN 0 ELSE 1 END, r.CreatedAt DESC, r.ReportId DESC
        """
    ).fetchall()

    return jsonify(
        {
            "complaints": [
                {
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
                }
                for r in rows
            ]
        }
    )


@admin_bp.put("/complaints/<raw_id>")
@require_admin
def update_complaint_status(raw_id: str):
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
    """Favori ürün sıralaması / popüler ürün takibi."""
    db = get_db()
    rows = db.execute(
        """
        SELECT
            l.ListingId,
            l.Title,
            l.Price,
            l.Status,
            l.City,
            l.ViewCount,
            c.Name AS CategoryName,
            u.FullName AS SellerName,
            COUNT(f.UserId) AS FavoriteCount
        FROM Listings l
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        INNER JOIN Users u ON u.UserId = l.SellerId
        LEFT JOIN Favorites f ON f.ListingId = l.ListingId
        GROUP BY l.ListingId, l.Title, l.Price, l.Status, l.City, l.ViewCount, c.Name, u.FullName
        ORDER BY FavoriteCount DESC, l.ViewCount DESC, l.ListingId ASC
        LIMIT 20
        """
    ).fetchall()

    return jsonify(
        {
            "listings": [
                {
                    "id": r["ListingId"],
                    "title": r["Title"],
                    "price": float(r["Price"]),
                    "status": r["Status"],
                    "city": r["City"],
                    "viewCount": r["ViewCount"],
                    "categoryName": r["CategoryName"],
                    "sellerName": r["SellerName"],
                    "favoriteCount": int(r["FavoriteCount"]),
                }
                for r in rows
            ]
        }
    )
