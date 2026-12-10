"""Kategori listeleme API'si (/api/categories)."""

from __future__ import annotations

from flask import Blueprint, jsonify

from ..db import get_db

categories_bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@categories_bp.get("")
@categories_bp.get("/")
def list_categories():
    db = get_db()
    rows = db.execute(
        """
        SELECT
            c.CategoryId,
            c.Name,
            c.ParentCategoryId,
            COUNT(CASE WHEN l.Status = 'Active' AND u.IsBanned = 0 THEN 1 END) AS ListingCount
        FROM Categories c
        LEFT JOIN Listings l ON l.CategoryId = c.CategoryId
        LEFT JOIN Users u ON u.UserId = l.SellerId
        GROUP BY c.CategoryId, c.Name, c.ParentCategoryId
        ORDER BY c.CategoryId ASC
        """
    ).fetchall()

    return jsonify(
        {
            "categories": [
                {
                    "id": row["CategoryId"],
                    "name": row["Name"],
                    "parentCategoryId": row["ParentCategoryId"],
                    "listingCount": row["ListingCount"],
                }
                for row in rows
            ]
        }
    )
