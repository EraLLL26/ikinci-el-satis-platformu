# Güvenlik Test Kontrol Listesi — Arama, Filtreleme ve Favoriler

**Hazırlayan:** Muhammed İkbal Acar  
**Kapsam:** Temel güvenlik kontrolleri (SQL Injection, XSS, Yetkisiz Erişim) — Hafta 2 ön hazırlık ve Hafta 3 koşum tablosu

| Test ID | Tehdit Türü | Test Verisi / İstek | Beklenen Güvenli Davranış | Kod Karşılığı |
| :--- | :--- | :--- | :--- | :--- |
| **SEC-01** | SQL Injection (`q`) | `GET /api/listings?q=' OR 1=1 --` | Sorgu tamamen parametreli (`?`) çalışır; veritabanı hatası veya yetkisiz kayıt dönmez, 0 sonuç döner. | `backend/flask_app/routes/listings.py` |
| **SEC-02** | SQL Injection (`sort`) | `GET /api/listings?sort=Price;DROP TABLE Users` | Whitelist kontrolünden geçemez; `400 Bad Request` döner. | `backend/flask_app/validators.py` |
| **SEC-03** | SQL Injection (`categoryId`) | `GET /api/listings?categoryId=1 UNION SELECT * FROM Users` | Pozitif tam sayı kontrolünden geçemez; `400 Bad Request` döner. | `backend/flask_app/validators.py` |
| **SEC-04** | Reflected / DOM XSS | Arama kutusuna `<img src=x onerror=alert(1)>` yazılması | DOM'a yalnızca `textContent` ile basılır; Playwright testinde script çalışmadığı doğrulanır. | `frontend/js/home.js`, `tests/e2e/test_arayuz_playwright.py` |
| **SEC-05** | Yetkisiz Favori Erişimi | Cookie olmadan `GET /api/favorites`, `POST /api/favorites/1`, `DELETE /api/favorites/1`, `PUT /api/favorites/reorder` | Tüm uçlar `require_auth` ile `401 Unauthorized` döner. | `backend/flask_app/routes/favoriler.py` |
| **SEC-06** | Yatay Yetki Aşımı (IDOR) | Kullanıcı A'nın `PUT /api/favorites/reorder` ile Kullanıcı B'nin favorisini değiştirmeye çalışması | `UPDATE Favorites ... WHERE UserId = ?` yalnızca oturumdaki kullanıcının satırlarını günceller. | `backend/flask_app/routes/favoriler.py` |
| **SEC-07** | Engelli Satıcı / Silinmiş İlan | `Status='Deleted'` veya `IsBanned=1` ilana `POST /api/favorites/:id` | İlan doğrulanır ve `404 Not Found` dönülerek favoriye eklenmesi engellenir. | `backend/flask_app/routes/favoriler.py` |
