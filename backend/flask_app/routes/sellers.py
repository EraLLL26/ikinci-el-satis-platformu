"""Satıcı profili, puanlama (SellerReviews) ve şikayet/raporlama (Reports) API'si."""

from __future__ import annotations

import sqlite3

from flask import Blueprint, g, jsonify, request

from ..auth_utils import optional_auth, require_auth
from ..db import get_db
from ..validators import (
    parse_positive_int,
    validate_report_create,
    validate_seller_review,
)

sellers_bp = Blueprint("sellers", __name__, url_prefix="/api/sellers")
reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@sellers_bp.get("/<raw_id>")
@optional_auth
def seller_profile(raw_id: str):
    try:
        seller_id = parse_positive_int(raw_id)
        if seller_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz satıcı kimliği."}), 400

    db = get_db()
    seller = db.execute(
        """
        SELECT UserId, FullName, City, Bio, CreatedAt, IsBanned
        FROM Users
        WHERE UserId = ?
        """,
        (seller_id,),
    ).fetchone()
    if not seller or seller["IsBanned"]:
        return jsonify({"message": "Satıcı profili bulunamadı."}), 404

    agg = db.execute(
        "SELECT COUNT(*) AS Cnt, COALESCE(AVG(Rating), 0) AS AvgRating FROM SellerReviews WHERE SellerId = ?",
        (seller_id,),
    ).fetchone()

    listings_rows = db.execute(
        """
        SELECT
            l.ListingId, l.Title, l.Price, l.Condition, l.City, l.CreatedAt,
            c.Name AS CategoryName,
            (SELECT li.ImageUrl FROM ListingImages li WHERE li.ListingId = l.ListingId ORDER BY li.SortOrder ASC, li.ImageId ASC LIMIT 1) AS ImageUrl,
            (SELECT COUNT(*) FROM Favorites f WHERE f.ListingId = l.ListingId) AS FavoriteCount
        FROM Listings l
        INNER JOIN Categories c ON c.CategoryId = l.CategoryId
        WHERE l.SellerId = ? AND l.Status = 'Active'
        ORDER BY l.CreatedAt DESC, l.ListingId DESC
        """,
        (seller_id,),
    ).fetchall()

    review_rows = db.execute(
        """
        SELECT
            sr.ReviewId, sr.Rating, sr.Comment, sr.CreatedAt,
            u.FullName AS ReviewerName,
            l.Title AS ListingTitle
        FROM SellerReviews sr
        INNER JOIN Users u ON u.UserId = sr.ReviewerId
        INNER JOIN OrderItems oi ON oi.OrderItemId = sr.OrderItemId
        INNER JOIN Listings l ON l.ListingId = oi.ListingId
        WHERE sr.SellerId = ?
        ORDER BY sr.CreatedAt DESC, sr.ReviewId DESC
        """,
        (seller_id,),
    ).fetchall()

    ratable_items = []
    if g.user and g.user["id"] != seller_id:
        ratable_rows = db.execute(
            """
            SELECT oi.OrderItemId, oi.ListingId, l.Title, oi.PriceAtSale, o.CreatedAt
            FROM OrderItems oi
            INNER JOIN Orders o ON o.OrderId = oi.OrderId
            INNER JOIN Listings l ON l.ListingId = oi.ListingId
            LEFT JOIN SellerReviews sr ON sr.OrderItemId = oi.OrderItemId
            WHERE o.BuyerId = ? AND o.PaymentStatus = 'Paid' AND oi.SellerId = ? AND sr.ReviewId IS NULL
            ORDER BY o.CreatedAt DESC, oi.OrderItemId DESC
            """,
            (g.user["id"], seller_id),
        ).fetchall()
        ratable_items = [
            {
                "orderItemId": r["OrderItemId"],
                "listingId": r["ListingId"],
                "title": r["Title"],
                "priceAtSale": float(r["PriceAtSale"]),
                "purchasedAt": r["CreatedAt"],
            }
            for r in ratable_rows
        ]

    return jsonify(
        {
            "seller": {
                "id": seller["UserId"],
                "fullName": seller["FullName"],
                "city": seller["City"],
                "bio": seller["Bio"],
                "createdAt": seller["CreatedAt"],
                "reviewCount": int(agg["Cnt"]),
                "avgRating": round(float(agg["AvgRating"]), 2) if agg["Cnt"] else 0.0,
            },
            "listings": [
                {
                    "id": r["ListingId"],
                    "title": r["Title"],
                    "price": float(r["Price"]),
                    "condition": r["Condition"],
                    "city": r["City"],
                    "createdAt": r["CreatedAt"],
                    "categoryName": r["CategoryName"],
                    "imageUrl": r["ImageUrl"],
                    "favoriteCount": int(r["FavoriteCount"] or 0),
                }
                for r in listings_rows
            ],
            "reviews": [
                {
                    "reviewId": r["ReviewId"],
                    "rating": int(r["Rating"]),
                    "comment": r["Comment"],
                    "reviewerName": r["ReviewerName"],
                    "listingTitle": r["ListingTitle"],
                    "createdAt": r["CreatedAt"],
                }
                for r in review_rows
            ],
            "ratableOrderItems": ratable_items,
        }
    )


@sellers_bp.post("/<raw_id>/reviews")
@require_auth
def create_seller_review(raw_id: str):
    try:
        seller_id = parse_positive_int(raw_id)
        if seller_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz satıcı kimliği."}), 400

    if seller_id == g.user["id"]:
        return jsonify({"message": "Kendi profilinize puan veremezsiniz."}), 400

    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_seller_review(body)
    if errors:
        return jsonify({"message": "Puanlama bilgileri geçersiz.", "errors": errors}), 400

    db = get_db()
    seller = db.execute("SELECT UserId FROM Users WHERE UserId = ? AND IsBanned = 0", (seller_id,)).fetchone()
    if not seller:
        return jsonify({"message": "Satıcı bulunamadı."}), 404

    order_item = db.execute(
        """
        SELECT oi.OrderItemId, oi.SellerId, o.BuyerId, o.PaymentStatus
        FROM OrderItems oi
        INNER JOIN Orders o ON o.OrderId = oi.OrderId
        WHERE oi.OrderItemId = ?
        """,
        (cleaned["orderItemId"],),
    ).fetchone()
    if not order_item:
        return jsonify({"message": "Sipariş kalemi bulunamadı."}), 404
    if (
        int(order_item["BuyerId"]) != g.user["id"]
        or int(order_item["SellerId"]) != seller_id
        or order_item["PaymentStatus"] != "Paid"
    ):
        return jsonify({"message": "Yalnızca bu satıcıdan tamamlanmış siparişiniz için puan verebilirsiniz."}), 403

    try:
        cur = db.execute(
            """
            INSERT INTO SellerReviews (SellerId, ReviewerId, OrderItemId, Rating, Comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (seller_id, g.user["id"], cleaned["orderItemId"], cleaned["rating"], cleaned["comment"]),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify({"message": "Bu sipariş kalemi için daha önce değerlendirme yaptınız."}), 409

    agg = db.execute(
        "SELECT COUNT(*) AS Cnt, COALESCE(AVG(Rating), 0) AS AvgRating FROM SellerReviews WHERE SellerId = ?",
        (seller_id,),
    ).fetchone()

    return (
        jsonify(
            {
                "message": "Değerlendirmeniz kaydedildi.",
                "reviewId": int(cur.lastrowid),
                "avgRating": round(float(agg["AvgRating"]), 2) if agg["Cnt"] else 0.0,
                "reviewCount": int(agg["Cnt"]),
            }
        ),
        201,
    )


@reports_bp.post("")
@reports_bp.post("/")
@require_auth
def create_report():
    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_report_create(body)
    if errors:
        return jsonify({"message": "Şikayet bilgileri geçersiz.", "errors": errors}), 400

    db = get_db()
    reported_user_id = cleaned["reportedUserId"]
    reported_listing_id = cleaned["reportedListingId"]

    if reported_listing_id is not None:
        listing = db.execute(
            "SELECT ListingId, SellerId FROM Listings WHERE ListingId = ? AND Status != 'Deleted'",
            (reported_listing_id,),
        ).fetchone()
        if not listing:
            return jsonify({"message": "Bildirilecek ilan bulunamadı."}), 404
        if int(listing["SellerId"]) == g.user["id"]:
            return jsonify({"message": "Kendi ilanınızı bildiremezsiniz."}), 400
        if reported_user_id is None:
            reported_user_id = int(listing["SellerId"])

    if reported_user_id is not None:
        user_row = db.execute("SELECT UserId FROM Users WHERE UserId = ?", (reported_user_id,)).fetchone()
        if not user_row:
            return jsonify({"message": "Bildirilecek kullanıcı bulunamadı."}), 404
        if reported_user_id == g.user["id"]:
            return jsonify({"message": "Kendi hesabınızı bildiremezsiniz."}), 400

    cur = db.execute(
        """
        INSERT INTO Reports (ReporterId, ReportedUserId, ReportedListingId, Reason, Status)
        VALUES (?, ?, ?, ?, 'Open')
        """,
        (g.user["id"], reported_user_id, reported_listing_id, cleaned["reason"]),
    )
    db.commit()

    return (
        jsonify(
            {
                "message": "Bildiriminiz alındı. Yönetici ekibimiz inceleyecektir.",
                "reportId": int(cur.lastrowid),
                "status": "Open",
            }
        ),
        201,
    )
