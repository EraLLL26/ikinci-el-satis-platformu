"""Başlangıç kategorileri, örnek satıcılar, 12 örnek ilan ve favori verisi."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from werkzeug.security import generate_password_hash

from .db import _connect, init_db

CATEGORIES = [
    "Elektronik",
    "Giyim",
    "Ev & Yaşam",
    "Araç & Yedek Parça",
    "Kitap & Hobi",
    "Spor",
    "Bebek & Çocuk",
]

SAMPLE_USERS = [
    ("Ayşe Yılmaz", "satici1@ikinciel.test", "Satici1234", "0532 100 10 10", "Ankara", "Temiz ve faturalı ürünler satıyorum.", "User"),
    ("Mehmet Kaya", "satici2@ikinciel.test", "Satici1234", "0533 200 20 20", "İstanbul", "Hızlı kargo ve elden teslim.", "User"),
    ("Zeynep Demir", "satici3@ikinciel.test", "Satici1234", "0534 300 30 30", "İzmir", "Öğrenci eşyaları ve kitaplar.", "User"),
    ("Muhammed İkbal Acar", "demo@ikinciel.test", "Test1234", "0532 000 00 00", "Ankara", "Hafta 1-2 test kullanıcısı", "User"),
    ("Platform Yöneticisi", "admin@ikinciel.test", "Admin1234", "0530 999 99 99", "İstanbul", "ikinciel sistem yöneticisi", "Admin"),
]

INITIAL_BANNED_WORDS = [
    "dolandırıcı",
    "iban",
    "havale",
    "sahte",
    "kapora",
    "küfür",
]

# (seller_email, category_name, title, description, price, condition, city, view_count, created_at)
SAMPLE_LISTINGS = [
    ("satici1@ikinciel.test", "Elektronik", "iPhone 12 128GB, temiz", "Pil sağlığı %88, orijinal kutu ve faturası mevcut. Ekran koruyucu ile çiziksiz kullanıldı.", 12500.0, "LikeNew", "Ankara", 142, "2026-12-10 08:00:00"),
    ("satici3@ikinciel.test", "Spor", "Dağ bisikleti 26 jant", "21 vites, ön amortisörlü, lastik ve fren bakımları yeni yapıldı.", 2750.0, "Good", "İzmir", 89, "2026-12-10 07:30:00"),
    ("satici1@ikinciel.test", "Elektronik", "Laptop i7 16GB RAM 512GB SSD", "Üniversite, yazılım geliştirme ve ofis işleri için ideal. Pil ömrü 6 saat.", 18900.0, "LikeNew", "Ankara", 210, "2026-12-10 06:00:00"),
    ("satici2@ikinciel.test", "Ev & Yaşam", "3'lü koltuk takımı, gri kumaş", "Leke tutmayan keten kumaş, açılıp yatak olabilir. Taşınma sebebiyle satılık.", 3200.0, "Good", "İstanbul", 75, "2026-12-09 14:20:00"),
    ("satici2@ikinciel.test", "Elektronik", "PlayStation 5 + 2 DualSense kol", "Avrupa garantili, kutulu ve çok az kullanıldı. 2 adet orijinal DualSense kol dahil.", 19750.0, "LikeNew", "Bursa", 196, "2026-12-10 05:15:00"),
    ("satici2@ikinciel.test", "Giyim", "Spor ayakkabı 42 numara", "Sadece iki kez denendi, numara küçük geldiği için satıyorum.", 850.0, "New", "Bursa", 41, "2026-12-08 12:00:00"),
    ("satici3@ikinciel.test", "Araç & Yedek Parça", "125cc scooter, düşük km", "8.500 km, tüm periyodik bakımları yetkili serviste yapıldı. Muayenesi yeni.", 95000.0, "Good", "Antalya", 164, "2026-12-09 11:00:00"),
    ("satici1@ikinciel.test", "Ev & Yaşam", "Filtre kahve makinesi, az kullanılmış", "Zamanlayıcılı cam karaf, sıcak tutma plakası çalışır durumda.", 1900.0, "LikeNew", "Ankara", 63, "2026-12-10 04:00:00"),
    ("satici3@ikinciel.test", "Bebek & Çocuk", "Katlanabilir bebek arabası", "Hafif alüminyum gövde, tek elle katlanabilir. Yağmurluk hediyeli.", 1450.0, "Good", "Antalya", 38, "2026-12-07 16:00:00"),
    ("satici2@ikinciel.test", "Kitap & Hobi", "Akustik gitar + taşıma kılıfı", "Başlangıç ve orta seviye için dengeli ton, yeni teller takılı.", 4100.0, "Good", "İstanbul", 92, "2026-12-10 03:00:00"),
    ("satici1@ikinciel.test", "Araç & Yedek Parça", "Audi A6 2.0 TDI, hasarsız", "Tramer kayıtsız, düzenli servis bakımlı, temiz aile aracı.", 685000.0, "Good", "Ankara", 315, "2026-12-10 09:00:00"),
    ("satici3@ikinciel.test", "Kitap & Hobi", "Üniversite ders kitapları seti", "Yazılım mühendisliği, test teknikleri ve veri yapıları kaynak kitapları.", 300.0, "Fair", "Konya", 29, "2026-12-09 09:30:00"),
]


def seed_database(db_path: str | Path) -> None:
    """Veritabanı boşsa kategorileri, örnek kullanıcıları, ilanları ve favorileri ekler."""
    init_db(db_path)
    conn: sqlite3.Connection = _connect(db_path)
    try:
        for cat in CATEGORIES:
            conn.execute("INSERT OR IGNORE INTO Categories (Name) VALUES (?)", (cat,))

        for full_name, email, pw, phone, city, bio, role in SAMPLE_USERS:
            exists = conn.execute("SELECT 1 FROM Users WHERE Email = ?", (email,)).fetchone()
            if not exists:
                conn.execute(
                    """
                    INSERT INTO Users (FullName, Email, PasswordHash, Phone, City, Bio, Role)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (full_name, email, generate_password_hash(pw), phone, city, bio, role),
                )

        listing_count = conn.execute("SELECT COUNT(*) FROM Listings").fetchone()[0]
        if listing_count == 0:
            users_by_email = {
                row["Email"]: row["UserId"]
                for row in conn.execute("SELECT UserId, Email FROM Users").fetchall()
            }
            cats_by_name = {
                row["Name"]: row["CategoryId"]
                for row in conn.execute("SELECT CategoryId, Name FROM Categories").fetchall()
            }

            inserted_ids: dict[str, int] = {}
            for seller_email, cat_name, title, desc, price, cond, city, views, created in SAMPLE_LISTINGS:
                cur = conn.execute(
                    """
                    INSERT INTO Listings (
                        SellerId, CategoryId, Title, Description, Price, Condition, City, Status, ViewCount, CreatedAt
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?, ?)
                    """,
                    (
                        users_by_email[seller_email],
                        cats_by_name[cat_name],
                        title,
                        desc,
                        price,
                        cond,
                        city,
                        views,
                        created,
                    ),
                )
                inserted_ids[title] = int(cur.lastrowid)

            # Popülerlik sıralaması için başlangıç favorileri
            u1 = users_by_email["satici1@ikinciel.test"]
            u2 = users_by_email["satici2@ikinciel.test"]
            u3 = users_by_email["satici3@ikinciel.test"]
            demo_u = users_by_email["demo@ikinciel.test"]

            seed_favs = [
                # Audi A6 -> 4 favori (en popüler)
                (u1, inserted_ids["Audi A6 2.0 TDI, hasarsız"], 0),
                (u2, inserted_ids["Audi A6 2.0 TDI, hasarsız"], 0),
                (u3, inserted_ids["Audi A6 2.0 TDI, hasarsız"], 0),
                (demo_u, inserted_ids["Audi A6 2.0 TDI, hasarsız"], 0),
                # Laptop i7 -> 3 favori
                (u2, inserted_ids["Laptop i7 16GB RAM 512GB SSD"], 1),
                (u3, inserted_ids["Laptop i7 16GB RAM 512GB SSD"], 1),
                (demo_u, inserted_ids["Laptop i7 16GB RAM 512GB SSD"], 1),
                # PlayStation 5 -> 2 favori
                (u1, inserted_ids["PlayStation 5 + 2 DualSense kol"], 1),
                (demo_u, inserted_ids["PlayStation 5 + 2 DualSense kol"], 2),
                # iPhone 12 -> 2 favori
                (u2, inserted_ids["iPhone 12 128GB, temiz"], 2),
                (u3, inserted_ids["iPhone 12 128GB, temiz"], 2),
                # Scooter -> 1 favori
                (u1, inserted_ids["125cc scooter, düşük km"], 2),
            ]
            for uid, lid, order in seed_favs:
                conn.execute(
                    "INSERT OR IGNORE INTO Favorites (UserId, ListingId, FavoriteOrder) VALUES (?, ?, ?)",
                    (uid, lid, order),
                )

            # Admin kategori satış raporu için geçmiş tamamlanmış örnek siparişler (Sold ilanlar)
            sold_1 = int(
                conn.execute(
                    """
                    INSERT INTO Listings (
                        SellerId, CategoryId, Title, Description, Price, Condition, City, Status, ViewCount, CreatedAt
                    )
                    VALUES (?, ?, ?, ?, ?, 'LikeNew', 'Ankara', 'Sold', 95, '2026-12-05 10:00:00')
                    """,
                    (
                        u1,
                        cats_by_name["Elektronik"],
                        "Bluetooth kulaklık, kutulu",
                        "Az kullanılmış kablosuz kulaklık, orijinal şarj kutusu dahil.",
                        1650.0,
                    ),
                ).lastrowid
            )
            sold_2 = int(
                conn.execute(
                    """
                    INSERT INTO Listings (
                        SellerId, CategoryId, Title, Description, Price, Condition, City, Status, ViewCount, CreatedAt
                    )
                    VALUES (?, ?, ?, ?, ?, 'Good', 'İstanbul', 'Sold', 64, '2026-12-06 15:30:00')
                    """,
                    (
                        u2,
                        cats_by_name["Ev & Yaşam"],
                        "Çalışma masası 120cm meşe",
                        "Sağlam metal ayaklı çalışma masası.",
                        2400.0,
                    ),
                ).lastrowid
            )
            ord_id = int(
                conn.execute(
                    "INSERT INTO Orders (BuyerId, TotalAmount, PaymentStatus, CreatedAt) VALUES (?, ?, 'Paid', '2026-12-07 11:00:00')",
                    (demo_u, 4050.0),
                ).lastrowid
            )
            conn.execute(
                "INSERT INTO OrderItems (OrderId, ListingId, SellerId, CategoryId, PriceAtSale) VALUES (?, ?, ?, ?, ?)",
                (ord_id, sold_1, u1, cats_by_name["Elektronik"], 1650.0),
            )
            conn.execute(
                "INSERT INTO OrderItems (OrderId, ListingId, SellerId, CategoryId, PriceAtSale) VALUES (?, ?, ?, ?, ?)",
                (ord_id, sold_2, u2, cats_by_name["Ev & Yaşam"], 2400.0),
            )

        # Yasaklı kelimeler
        for word in INITIAL_BANNED_WORDS:
            conn.execute("INSERT OR IGNORE INTO BannedWords (Word) VALUES (?)", (word,))

        # Admin sohbet & yasaklı kelime analizi için örnek sohbetler
        conv_count = conn.execute("SELECT COUNT(*) FROM Conversations").fetchone()[0]
        if conv_count == 0:
            users_by_email = {
                row["Email"]: row["UserId"]
                for row in conn.execute("SELECT UserId, Email FROM Users").fetchall()
            }
            iphone_row = conn.execute(
                "SELECT ListingId, SellerId FROM Listings WHERE Title LIKE 'iPhone%' LIMIT 1"
            ).fetchone()
            ps5_row = conn.execute(
                "SELECT ListingId, SellerId FROM Listings WHERE Title LIKE 'PlayStation%' LIMIT 1"
            ).fetchone()
            if iphone_row and ps5_row:
                u2 = users_by_email["satici2@ikinciel.test"]
                u3 = users_by_email["satici3@ikinciel.test"]
                demo_u = users_by_email["demo@ikinciel.test"]

                c1 = int(
                    conn.execute(
                        "INSERT INTO Conversations (ListingId, BuyerId, SellerId) VALUES (?, ?, ?)",
                        (iphone_row["ListingId"], demo_u, iphone_row["SellerId"]),
                    ).lastrowid
                )
                conn.execute(
                    "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, 0)",
                    (c1, demo_u, "Merhaba, telefonun pil sağlığı ve faturası duruyor mu?"),
                )
                conn.execute(
                    "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, 0)",
                    (c1, iphone_row["SellerId"], "Evet, %88 pil sağlığı ve orijinal faturası mevcut."),
                )

                c2 = int(
                    conn.execute(
                        "INSERT INTO Conversations (ListingId, BuyerId, SellerId) VALUES (?, ?, ?)",
                        (ps5_row["ListingId"], u3, ps5_row["SellerId"]),
                    ).lastrowid
                )
                conn.execute(
                    "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, 0)",
                    (c2, u3, "Merhaba, elden teslim mümkün mü?"),
                )
                conn.execute(
                    "INSERT INTO Messages (ConversationId, SenderId, Body, IsFlagged) VALUES (?, ?, ?, 1)",
                    (c2, u2, "Önce iban üzerinden kapora havale edersen ürünü ayırayım, yoksa satarım."),
                )

        # Admin şikayet/rapor ekranı için örnek raporlar
        report_count = conn.execute("SELECT COUNT(*) FROM Reports").fetchone()[0]
        if report_count == 0:
            users_by_email = {
                row["Email"]: row["UserId"]
                for row in conn.execute("SELECT UserId, Email FROM Users").fetchall()
            }
            ps5_row = conn.execute(
                "SELECT ListingId, SellerId FROM Listings WHERE Title LIKE 'PlayStation%' LIMIT 1"
            ).fetchone()
            if ps5_row:
                conn.execute(
                    """
                    INSERT INTO Reports (ReporterId, ReportedUserId, ReportedListingId, Reason, Status)
                    VALUES (?, ?, ?, ?, 'Open')
                    """,
                    (
                        users_by_email["satici3@ikinciel.test"],
                        ps5_row["SellerId"],
                        ps5_row["ListingId"],
                        "Satıcı platform dışı IBAN kapora talep etti.",
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO Reports (ReporterId, ReportedUserId, ReportedListingId, Reason, Status)
                    VALUES (?, ?, ?, ?, 'Open')
                    """,
                    (
                        users_by_email["demo@ikinciel.test"],
                        None,
                        ps5_row["ListingId"],
                        "İlan görseli ve garanti bilgisi yeterince net değil.",
                    ),
                )

        conn.commit()
    finally:
        conn.close()
