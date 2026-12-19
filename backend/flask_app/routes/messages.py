"""Kullanıcılar arası sohbet ve mesajlaşma API'si (/api/conversations)."""

from __future__ import annotations

import sqlite3
from typing import Any

from flask import Blueprint, g, jsonify, request

from ..auth_utils import require_auth
from ..db import get_db, tr_lower
from ..validators import clean_str, parse_positive_int, validate_chat_message

messages_bp = Blueprint("messages", __name__, url_prefix="/api/conversations")


def _contains_banned_word(db: sqlite3.Connection, text: str) -> int:
    lowered = tr_lower(text)
    words = [tr_lower(r["Word"]) for r in db.execute("SELECT Word FROM BannedWords").fetchall()]
    return 1 if any(w and w in lowered for w in words) else 0


def _map_conversation(row: Any, viewer_id: int) -> dict[str, Any]:
    is_buyer = int(row["BuyerId"]) == viewer_id
    return {
        "conversationId": row["ConversationId"],
        "listingId": row["ListingId"],
        "listingTitle": row["ListingTitle"],
        "listingPrice": float(row["ListingPrice"]),
        "listingStatus": row["ListingStatus"],
        "buyerId": row["BuyerId"],
        "buyerName": row["BuyerName"],
        "sellerId": row["SellerId"],
        "sellerName": row["SellerName"],
        "otherUserId": row["SellerId"] if is_buyer else row["BuyerId"],
        "otherUserName": row["SellerName"] if is_buyer else row["BuyerName"],
        "lastMessage": row["LastMessage"],
        "lastSentAt": row["LastSentAt"] or row["CreatedAt"],
        "messageCount": int(row["MessageCount"] or 0),
        "createdAt": row["CreatedAt"],
    }


@messages_bp.get("")
@messages_bp.get("/")
@require_auth
def list_my_conversations():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            c.ConversationId,
            c.ListingId,
            c.BuyerId,
            c.SellerId,
            c.CreatedAt,
            l.Title AS ListingTitle,
            l.Price AS ListingPrice,
            l.Status AS ListingStatus,
            b.FullName AS BuyerName,
            s.FullName AS SellerName,
            (
                SELECT m.Body
                FROM Messages m
                WHERE m.ConversationId = c.ConversationId
                ORDER BY m.SentAt DESC, m.MessageId DESC
                LIMIT 1
            ) AS LastMessage,
            (
                SELECT m.SentAt
                FROM Messages m
                WHERE m.ConversationId = c.ConversationId
                ORDER BY m.SentAt DESC, m.MessageId DESC
                LIMIT 1
            ) AS LastSentAt,
            (
                SELECT COUNT(*)
                FROM Messages m
                WHERE m.ConversationId = c.ConversationId
            ) AS MessageCount
        FROM Conversations c
        INNER JOIN Listings l ON l.ListingId = c.ListingId
        INNER JOIN Users b ON b.UserId = c.BuyerId
        INNER JOIN Users s ON s.UserId = c.SellerId
        WHERE c.BuyerId = ? OR c.SellerId = ?
        ORDER BY COALESCE(LastSentAt, c.CreatedAt) DESC, c.ConversationId DESC
        """,
        (g.user["id"], g.user["id"]),
    ).fetchall()
    return jsonify(
        {
            "conversations": [_map_conversation(r, g.user["id"]) for r in rows],
            "total": len(rows),
        }
    )


@messages_bp.post("")
@messages_bp.post("/")
@require_auth
def start_or_get_conversation():
    body = request.get_json(silent=True) or {}
    try:
        listing_id = parse_positive_int(body.get("listingId"))
        if listing_id is None:
            raise ValueError()
    except ValueError:
        return (
            jsonify(
                {
                    "message": "Geçerli bir ilan seçiniz.",
                    "errors": {"listingId": "Geçerli bir ilan seçiniz."},
                }
            ),
            400,
        )

    initial_text = clean_str(body.get("body"))
    if "body" in body and body.get("body") is not None and initial_text:
        msg_errors, initial_text = validate_chat_message({"body": initial_text})
        if msg_errors:
            return jsonify({"message": "Mesaj geçersiz.", "errors": msg_errors}), 400

    db = get_db()
    listing = db.execute(
        """
        SELECT l.ListingId, l.SellerId, l.Status, u.IsBanned AS SellerBanned
        FROM Listings l
        INNER JOIN Users u ON u.UserId = l.SellerId
        WHERE l.ListingId = ?
        """,
        (listing_id,),
    ).fetchone()
    if not listing or listing["Status"] != "Active" or listing["SellerBanned"]:
        return jsonify({"message": "İlan bulunamadı veya aktif değil."}), 404
    if int(listing["SellerId"]) == g.user["id"]:
        return jsonify({"message": "Kendi ilanınız için sohbet başlatamazsınız."}), 400

    existing = db.execute(
        "SELECT ConversationId FROM Conversations WHERE ListingId = ? AND BuyerId = ?",
        (listing_id, g.user["id"]),
    ).fetchone()

    created = False
    with db:
        if existing:
            conv_id = int(existing["ConversationId"])
        else:
            cur = db.execute(
                "INSERT INTO Conversations (ListingId, BuyerId, SellerId) VALUES (?, ?, ?)",
                (listing_id, g.user["id"], listing["SellerId"]),
            )
            conv_id = int(cur.lastrowid)
            created = True

        if initial_text:
            is_flagged = _contains_banned_word(db, initial_text)
            db.execute(
                "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, ?)",
                (conv_id, g.user["id"], initial_text, is_flagged),
            )

    row = db.execute(
        """
        SELECT
            c.ConversationId, c.ListingId, c.BuyerId, c.SellerId, c.CreatedAt,
            l.Title AS ListingTitle, l.Price AS ListingPrice, l.Status AS ListingStatus,
            b.FullName AS BuyerName, s.FullName AS SellerName,
            (SELECT m.Body FROM Messages m WHERE m.ConversationId = c.ConversationId ORDER BY m.SentAt DESC, m.MessageId DESC LIMIT 1) AS LastMessage,
            (SELECT m.SentAt FROM Messages m WHERE m.ConversationId = c.ConversationId ORDER BY m.SentAt DESC, m.MessageId DESC LIMIT 1) AS LastSentAt,
            (SELECT COUNT(*) FROM Messages m WHERE m.ConversationId = c.ConversationId) AS MessageCount
        FROM Conversations c
        INNER JOIN Listings l ON l.ListingId = c.ListingId
        INNER JOIN Users b ON b.UserId = c.BuyerId
        INNER JOIN Users s ON s.UserId = c.SellerId
        WHERE c.ConversationId = ?
        """,
        (conv_id,),
    ).fetchone()
    return (
        jsonify({"conversation": _map_conversation(row, g.user["id"])}),
        201 if created else 200,
    )


@messages_bp.get("/<raw_id>/messages")
@require_auth
def get_conversation_messages(raw_id: str):
    try:
        conv_id = parse_positive_int(raw_id)
        if conv_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz sohbet kimliği."}), 400

    db = get_db()
    conv = db.execute(
        """
        SELECT
            c.ConversationId, c.ListingId, c.BuyerId, c.SellerId, c.CreatedAt,
            l.Title AS ListingTitle, l.Price AS ListingPrice, l.Status AS ListingStatus,
            b.FullName AS BuyerName, s.FullName AS SellerName,
            NULL AS LastMessage, NULL AS LastSentAt, 0 AS MessageCount
        FROM Conversations c
        INNER JOIN Listings l ON l.ListingId = c.ListingId
        INNER JOIN Users b ON b.UserId = c.BuyerId
        INNER JOIN Users s ON s.UserId = c.SellerId
        WHERE c.ConversationId = ?
        """,
        (conv_id,),
    ).fetchone()
    if not conv:
        return jsonify({"message": "Sohbet bulunamadı."}), 404
    if g.user["id"] not in (int(conv["BuyerId"]), int(conv["SellerId"])):
        return jsonify({"message": "Bu sohbete erişim yetkiniz yok."}), 403

    rows = db.execute(
        """
        SELECT m.MessageId, m.SenderId, u.FullName AS SenderName, m.Body, m.IsFlagged, m.SentAt
        FROM Messages m
        INNER JOIN Users u ON u.UserId = m.SenderId
        WHERE m.ConversationId = ?
        ORDER BY m.SentAt ASC, m.MessageId ASC
        """,
        (conv_id,),
    ).fetchall()

    return jsonify(
        {
            "conversation": _map_conversation(conv, g.user["id"]),
            "messages": [
                {
                    "messageId": r["MessageId"],
                    "senderId": r["SenderId"],
                    "senderName": r["SenderName"],
                    "isMine": int(r["SenderId"]) == g.user["id"],
                    "body": r["Body"],
                    "isFlagged": bool(r["IsFlagged"]),
                    "sentAt": r["SentAt"],
                }
                for r in rows
            ],
        }
    )


@messages_bp.post("/<raw_id>/messages")
@require_auth
def send_message(raw_id: str):
    try:
        conv_id = parse_positive_int(raw_id)
        if conv_id is None:
            raise ValueError()
    except ValueError:
        return jsonify({"message": "Geçersiz sohbet kimliği."}), 400

    db = get_db()
    conv = db.execute(
        "SELECT ConversationId, BuyerId, SellerId FROM Conversations WHERE ConversationId = ?",
        (conv_id,),
    ).fetchone()
    if not conv:
        return jsonify({"message": "Sohbet bulunamadı."}), 404
    if g.user["id"] not in (int(conv["BuyerId"]), int(conv["SellerId"])):
        return jsonify({"message": "Bu sohbete mesaj gönderme yetkiniz yok."}), 403

    body = request.get_json(silent=True) or {}
    errors, text = validate_chat_message(body)
    if errors:
        return jsonify({"message": "Mesaj geçersiz.", "errors": errors}), 400

    is_flagged = _contains_banned_word(db, text)
    cur = db.execute(
        "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, ?)",
        (conv_id, g.user["id"], text, is_flagged),
    )
    db.commit()
    msg_id = int(cur.lastrowid)

    row = db.execute(
        """
        SELECT m.MessageId, m.SenderId, u.FullName AS SenderName, m.Body, m.IsFlagged, m.SentAt
        FROM Messages m
        INNER JOIN Users u ON u.UserId = m.SenderId
        WHERE m.MessageId = ?
        """,
        (msg_id,),
    ).fetchone()

    return (
        jsonify(
            {
                "message": "Mesaj gönderildi.",
                "item": {
                    "messageId": row["MessageId"],
                    "senderId": row["SenderId"],
                    "senderName": row["SenderName"],
                    "isMine": True,
                    "body": row["Body"],
                    "isFlagged": bool(row["IsFlagged"]),
                    "sentAt": row["SentAt"],
                },
            }
        ),
        201,
    )
