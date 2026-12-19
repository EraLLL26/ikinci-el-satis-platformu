"""SQLite veritabanı bağlantısı ve şema yönetimi (schema.sql ile birebir uyumlu)."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from flask import current_app, g

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "ikinciel.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Users (
    UserId        INTEGER PRIMARY KEY AUTOINCREMENT,
    FullName      TEXT NOT NULL,
    Email         TEXT NOT NULL UNIQUE,
    PasswordHash  TEXT NOT NULL,
    Phone         TEXT NULL,
    City          TEXT NULL,
    Bio           TEXT NULL,
    AvatarUrl     TEXT NULL,
    Role          TEXT NOT NULL DEFAULT 'User' CHECK (Role IN ('User', 'Admin')),
    IsBanned      INTEGER NOT NULL DEFAULT 0,
    BanReason     TEXT NULL,
    CreatedAt     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS Categories (
    CategoryId        INTEGER PRIMARY KEY AUTOINCREMENT,
    Name              TEXT NOT NULL UNIQUE,
    ParentCategoryId  INTEGER NULL REFERENCES Categories(CategoryId)
);

CREATE TABLE IF NOT EXISTS Listings (
    ListingId    INTEGER PRIMARY KEY AUTOINCREMENT,
    SellerId     INTEGER NOT NULL REFERENCES Users(UserId),
    CategoryId   INTEGER NOT NULL REFERENCES Categories(CategoryId),
    Title        TEXT NOT NULL CHECK (length(Title) >= 5),
    Description  TEXT NOT NULL,
    Price        REAL NOT NULL CHECK (Price > 0 AND Price <= 10000000),
    Condition    TEXT NOT NULL DEFAULT 'Good' CHECK (Condition IN ('New', 'LikeNew', 'Good', 'Fair')),
    City         TEXT NULL,
    Status       TEXT NOT NULL DEFAULT 'Active' CHECK (Status IN ('Active', 'Sold', 'Deleted')),
    ViewCount    INTEGER NOT NULL DEFAULT 0,
    CreatedAt    TEXT NOT NULL DEFAULT (datetime('now')),
    UpdatedAt    TEXT NULL
);

CREATE INDEX IF NOT EXISTS IX_Listings_Category_Price ON Listings(CategoryId, Price);
CREATE INDEX IF NOT EXISTS IX_Listings_CreatedAt      ON Listings(CreatedAt DESC);

CREATE TABLE IF NOT EXISTS ListingImages (
    ImageId    INTEGER PRIMARY KEY AUTOINCREMENT,
    ListingId  INTEGER NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    ImageUrl   TEXT NOT NULL,
    SortOrder  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Favorites (
    UserId        INTEGER NOT NULL REFERENCES Users(UserId),
    ListingId     INTEGER NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    FavoriteOrder INTEGER NOT NULL DEFAULT 0,
    CreatedAt     TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (UserId, ListingId)
);

CREATE TABLE IF NOT EXISTS CartItems (
    CartItemId    INTEGER PRIMARY KEY AUTOINCREMENT,
    UserId        INTEGER NOT NULL REFERENCES Users(UserId),
    ListingId     INTEGER NOT NULL REFERENCES Listings(ListingId) ON DELETE CASCADE,
    AddedAt       TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (UserId, ListingId)
);

CREATE TABLE IF NOT EXISTS Orders (
    OrderId       INTEGER PRIMARY KEY AUTOINCREMENT,
    BuyerId       INTEGER NOT NULL REFERENCES Users(UserId),
    TotalAmount   REAL NOT NULL CHECK (TotalAmount >= 0),
    PaymentStatus TEXT NOT NULL DEFAULT 'Paid' CHECK (PaymentStatus IN ('Paid', 'Failed', 'Refunded')),
    CreatedAt     TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS OrderItems (
    OrderItemId   INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderId       INTEGER NOT NULL REFERENCES Orders(OrderId) ON DELETE CASCADE,
    ListingId     INTEGER NOT NULL REFERENCES Listings(ListingId),
    SellerId      INTEGER NOT NULL REFERENCES Users(UserId),
    CategoryId    INTEGER NOT NULL REFERENCES Categories(CategoryId),
    PriceAtSale   REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS Offers (
    OfferId       INTEGER PRIMARY KEY AUTOINCREMENT,
    ListingId     INTEGER NOT NULL REFERENCES Listings(ListingId),
    BuyerId       INTEGER NOT NULL REFERENCES Users(UserId),
    OfferedPrice  REAL NOT NULL CHECK (OfferedPrice > 0),
    Status        TEXT NOT NULL DEFAULT 'Pending' CHECK (Status IN ('Pending', 'Accepted', 'Rejected')),
    CreatedAt     TEXT NOT NULL DEFAULT (datetime('now')),
    RespondedAt   TEXT NULL
);

CREATE TABLE IF NOT EXISTS Conversations (
    ConversationId INTEGER PRIMARY KEY AUTOINCREMENT,
    ListingId      INTEGER NOT NULL REFERENCES Listings(ListingId),
    BuyerId        INTEGER NOT NULL REFERENCES Users(UserId),
    SellerId       INTEGER NOT NULL REFERENCES Users(UserId),
    CreatedAt      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (ListingId, BuyerId),
    CHECK (BuyerId <> SellerId)
);

CREATE TABLE IF NOT EXISTS Messages (
    MessageId      INTEGER PRIMARY KEY AUTOINCREMENT,
    ConversationId INTEGER NOT NULL REFERENCES Conversations(ConversationId) ON DELETE CASCADE,
    SenderId       INTEGER NOT NULL REFERENCES Users(UserId),
    Body           TEXT NOT NULL,
    IsFlagged      INTEGER NOT NULL DEFAULT 0,
    SentAt         TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS IX_Messages_Conv ON Messages(ConversationId, SentAt);

CREATE TABLE IF NOT EXISTS SellerReviews (
    ReviewId     INTEGER PRIMARY KEY AUTOINCREMENT,
    SellerId     INTEGER NOT NULL REFERENCES Users(UserId),
    ReviewerId   INTEGER NOT NULL REFERENCES Users(UserId),
    OrderItemId  INTEGER NOT NULL REFERENCES OrderItems(OrderItemId),
    Rating       INTEGER NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Comment      TEXT NULL,
    CreatedAt    TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (OrderItemId),
    CHECK (SellerId <> ReviewerId)
);

CREATE TABLE IF NOT EXISTS Reports (
    ReportId          INTEGER PRIMARY KEY AUTOINCREMENT,
    ReporterId        INTEGER NOT NULL REFERENCES Users(UserId),
    ReportedUserId    INTEGER NULL REFERENCES Users(UserId),
    ReportedListingId INTEGER NULL REFERENCES Listings(ListingId),
    Reason            TEXT NOT NULL,
    Status            TEXT NOT NULL DEFAULT 'Open' CHECK (Status IN ('Open', 'Reviewed', 'Dismissed')),
    CreatedAt         TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (ReportedUserId IS NOT NULL OR ReportedListingId IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS BannedWords (
    WordId INTEGER PRIMARY KEY AUTOINCREMENT,
    Word   TEXT NOT NULL UNIQUE
);
"""


def tr_lower(value: str | None) -> str:
    """Türkçe karakter duyarlı küçük harf dönüşümü (İ->i, I->ı)."""
    if value is None:
        return ""
    return value.replace("İ", "i").replace("I", "ı").lower()


def _connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.create_function("tr_lower", 1, tr_lower)
    return conn


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = current_app.config.get("DATABASE", str(DEFAULT_DB_PATH))
        os.makedirs(Path(db_path).parent, exist_ok=True)
        g.db = _connect(db_path)
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(db_path: str | Path | None = None) -> None:
    target = db_path or current_app.config.get("DATABASE", str(DEFAULT_DB_PATH))
    os.makedirs(Path(target).parent, exist_ok=True)
    conn = _connect(target)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
