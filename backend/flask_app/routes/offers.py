"""Fiyat teklifi API'si (/api/offers)."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_auth
from ..db import get_db
from ..validators import parse_positive_int, validate_offer_payload, validate_offer_response

offers_bp = Blueprint("offers", __name__, url_prefix="/api/offers")


def _map_offer(row: Any) -> dict[str, Any]:
    return {
        "offerId": row["OfferId"],
        "listingId": row["ListingId"],
        "listingTitle": row["ListingTitle"],
        "listingPrice": float(row["ListingPrice"]),
        "listingStatus": row["ListingStatus"],
        "buyerId": row["BuyerId"],
        "buyerName": row["BuyerName"],
        "sellerId": row["SellerId"],
        "sellerName": row["SellerName"],
        "offeredPrice": float(row["OfferedPrice"]),
        "status": row["Status"],
        "createdAt": row["CreatedAt"],
        "respondedAt": row["RespondedAt"],
    }


@offers_bp.get("/sent")
@require_auth
def sent_offers():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            o.OfferId, o.ListingId, o.BuyerId, o.OfferedPrice, o.Status, o.CreatedAt, o.RespondedAt,
            l.Title AS ListingTitle, l.Price AS ListingPrice, l.Status AS ListingStatus, l.SellerId,
            b.FullName AS BuyerName, s.FullName AS SellerName
        FROM Offers o
        INNER JOIN Listings l ON l.ListingId = o.ListingId
        INNER JOIN Users b ON b.UserId = o.BuyerId
        INNER JOIN Users s ON s.UserId = l.SellerId
        WHERE o.BuyerId = ?
        ORDER BY o.CreatedAt DESC, o.OfferId DESC
        """,
        (g.user["id"],),
    ).fetchall()
    return jsonify({"offers": [_map_offer(r) for r in rows], "total": len(rows)})


@offers_bp.get("/received")
@require_auth
def received_offers():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            o.OfferId, o.ListingId, o.BuyerId, o.OfferedPrice, o.Status, o.CreatedAt, o.RespondedAt,
            l.Title AS ListingTitle, l.Price AS ListingPrice, l.Status AS ListingStatus, l.SellerId,
            b.FullName AS BuyerName, s.FullName AS SellerName
        FROM Offers o
        INNER JOIN Listings l ON l.ListingId = o.ListingId
        INNER JOIN Users b ON b.UserId = o.BuyerId
        INNER JOIN Users s ON s.UserId = l.SellerId
        WHERE l.SellerId = ? AND l.Status != 'Deleted'
        ORDER BY CASE WHEN o.Status = 'Pending' THEN 0 ELSE 1 END, o.CreatedAt DESC, o.OfferId DESC
        """,
        (g.user["id"],),
    ).fetchall()
    return jsonify({"offers": [_map_offer(r) for r in rows], "total": len(rows)})


@offers_bp.post("")
@offers_bp.post("/")
@require_auth
def create_offer():
    body = request.get_json(silent=True) or {}
    errors, cleaned = validate_offer_payload(body)
    if errors:
        return jsonify({"message": "Teklif bilgileri geçersiz.", "errors": errors}), 400

    db = get_db()
    listing = db.execute(
        """
        SELECT l.ListingId, l.SellerId, l.Status, u.IsBanned AS SellerBanned
        FROM Listings l
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE l.ListingId = ?
        """,
        (cleaned["listingId"],),
    ).fetchone()
    if not listing or listing["Status"] != "Active" or listing["SellerBanned"]:
        return jsonify({"message": "İlan bulunamadı veya artık satışta değil."}), 404
    if int(listing["SellerId"]) == g.user["id"]:
        return jsonify({"message": "Kendi ilanınıza fiyat teklifi veremezsiniz."}), 400

    cur = db.execute(
        "INSERT INTO Offers (ListingId, BuyerId, OfferedPrice, Status) VALUES (?, ?, ?, 'Pending')",
        (cleaned["listingId"], g.user["id"], cleaned["offeredPrice"]),
    )
    db.commit()
    offer_id = int(cur.lastrowid)

    row = db.execute(
        """
        SELECT
            o.OfferId, o.ListingId, o.BuyerId, o.OfferedPrice, o.Status, o.CreatedAt, o.RespondedAt,
            l.Title AS ListingTitle, l.Price AS ListingPrice, l.Status AS ListingStatus, l.SellerId,
            b.FullName AS BuyerName, s.FullName AS SellerName
        FROM Offers o
        INNER JOIN Listings l ON l.ListingId = o.ListingId
        INNER JOIN Users b ON b.UserId = o.BuyerId
        INNER JOIN Users s ON s.UserId = l.SellerId
        WHERE o.OfferId = ?
        """,
        (offer_id,),
    ).fetchone()
    return jsonify({"message": "Fiyat teklifiniz satıcıya iletildi.", "offer": _map_offer(row)}), 201


@offers_bp.put("/<raw_id>/respond")
@require_auth
def respond_offer(raw_id: str):
    try:
        offer_id = parse_positive_int(raw_id)
        if offer_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz teklif kimliği."}), 400

    body = request.get_json(silent=True) or {}
    errors, new_status = validate_offer_response(body)
    if errors:
        return jsonify({"message": "Teklif yanıtı geçersiz.", "errors": errors}), 400

    db = get_db()
    offer = db.execute(
        """
        SELECT o.OfferId, o.Status, l.SellerId
        FROM Offers o
        INNER JOIN Listings l ON l.ListingId = o.ListingId
        WHERE o.OfferId = ?
        """,
        (offer_id,),
    ).fetchone()
    if not offer:
        return jsonify({"message": "Teklif bulunamadı."}), 404
    if int(offer["SellerId"]) != g.user["id"]:
        return jsonify({"message": "Bu teklife yalnızca ilan sahibi yanıt verebilir."}), 403
    if offer["Status"] != "Pending":
        return jsonify({"message": "Bu teklif zaten yanıtlanmış."}), 409

    db.execute(
        "UPDATE Offers SET Status = ?, RespondedAt = datetime('now') WHERE OfferId = ?",
        (new_status, offer_id),
    )
    db.commit()
    return jsonify(
        {
            "message": "Teklif kabul edildi." if new_status == "Accepted" else "Teklif reddedildi.",
            "offerId": offer_id,
            "status": new_status,
        }
    )
