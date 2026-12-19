# Hafta 4 — Final Regresyon ve Test Özet Raporu

**Proje:** İkinci El Ürün Alım-Satım Web Platformu (`ikinciel`)  
**Ders:** Yazılım Kalite Güvence Testi Dönem Projesi  
**Tarih:** 2026-12-19  
**Ekip:** Ömer Faruk Eral, Muhammed İkbal Acar  

---

## 1. Genel Test Özeti

Son regresyon koşusu (`pytest -v`) tüm modüller entegre edildikten sonra **sıfır hata** ile tamamlanmıştır:

| Test Kategorisi | İşaretçi (`pytest -m`) | Toplam Test | Geçen (`PASS`) | Kalan (`FAIL`) | Atlanan (`SKIP`) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Fonksiyonel & Sınır Değer (BVA)** | `functional` | 84 | 84 | 0 | 0 |
| **Güvenlik (SQLi, XSS, 401/403, IDOR)** | `security` | 17 | 17 | 0 | 0 |
| **Playwright E2E, UI & Mobil Uyum** | `e2e` | 16 | 16 | 0 | 0 |
| **TOPLAM** | *(tüm paket)* | **117** | **117** | **0** | **0** |

* **Toplam Koşu Süresi:** `101.16s` (`pytest -v`)
* **Çıkış Kriteri (Exit Criteria) Durumu:** **KARŞILANDI (%100 başarı; hedef >= %95)**

---

## 2. Modül Bazlı Kalite Güvence Kapsamı

| Modül | İlgili Dosyalar | Test Dosyaları | Durum |
| :--- | :--- | :--- | :---: |
| **Kimlik Doğrulama & Profil** | `backend/flask_app/routes/auth.py`, `validators.py`, `login.html`, `register.html`, `profile.html` | `test_bva_validators.py`, `test_playwright_ui.py` | PASS |
| **Arama, Filtreleme & Sıralama** | `routes/categories.py`, `routes/listings.py`, `index.html`, `home.js` | `test_api_search_and_favorites.py`, `test_bva_validators.py`, `test_security_api.py`, `test_playwright_ui.py` | PASS |
| **İlan Yönetimi (CRUD)** | `routes/listings.py`, `my-listings.html`, `my-listings.js` | `test_listings_crud.py`, `test_listings_security.py`, `test_playwright_listings.py` | PASS |
| **Favoriler & Özel Sıralama** | `routes/favorites.py`, `favorites.html`, `favorites.js` | `test_api_search_and_favorites.py`, `test_security_api.py`, `test_playwright_ui.py` | PASS |
| **Sepet & Simüle Ödeme** | `routes/cart.py`, `cart.html`, `cart.js` | `test_cart_and_checkout.py`, `test_week3_security.py`, `test_playwright_week3.py` | PASS |
| **Admin Paneli & Denetim** | `routes/admin.py`, `admin.html`, `admin.js` | `test_admin_panel.py`, `test_week3_security.py`, `test_playwright_week3.py` | PASS |
| **Fiyat Teklifleri** | `routes/offers.py`, `offers.html`, `offers.js` | `test_week4_offers_chat_reviews_reports.py`, `test_week4_security.py`, `test_playwright_week4.py` | PASS |
| **Kullanıcılar Arası Sohbet** | `routes/messages.py`, `chat.html`, `chat.js` | `test_week4_offers_chat_reviews_reports.py`, `test_week4_security.py`, `test_playwright_week4.py` | PASS |
| **Satıcı Profili, Puanlama & Raporlama** | `routes/sellers.py`, `seller.html`, `seller.js` | `test_week4_offers_chat_reviews_reports.py`, `test_week4_security.py`, `test_playwright_week4.py` | PASS |

---

## 3. Regresyon Sırasında Yakalanan ve Düzeltilen Hatalar

| Bug ID | Önem | Modül | Tespit Edilen Hata | Düzeltme ve Doğrulama |
| :--- | :---: | :--- | :--- | :--- |
| **BUG-W4-01** | P3 (Orta) | Satıcı Puanlama (`seller.js`) | Son satın alınan ürün puanlandıktan sonra `loadSellerProfile()` çağrısı `#review-card` alanını gizlediği için `#review-alert` başarı mesajı görünmez hale geliyordu. | Başarı mesajı `loadSellerProfile()` sonrası üstteki `#seller-alert` kutusuna taşındı; `test_playwright_week4.py` ile doğrulandı. |
| **BUG-W4-02** | P3 (Orta) | Fiyat Teklifleri (`offers.js`) | Teklif kabul/red işleminden sonra çağrılan `loadOffers()` fonksiyonu başındaki `hideAlert(offersAlert)` satırı başarı uyarısını anında temizliyordu. | `showAlert()` çağrısı `await loadOffers()` sonrasına alındı; `test_playwright_week4.py` ile doğrulandı. |

---

## 4. Güvenlik ve Duyarlılık Doğrulaması

* **SQL Injection:** Tüm veritabanı sorguları parametreli (`?`) çalıştırılır; sıralama parametreleri beyaz liste (`ORDER_BY_MAP`, `FAV_ORDER_MAP`) ile eşlenir.
* **XSS Koruması:** Frontend'de tüm kullanıcı girdileri DOM'a `textContent` ile basılır; ilan görsel adreslerinde `javascript:` / `data:` şemaları reddedilir.
* **Yetkilendirme & IDOR:** Girişsiz kullanıcılar korunan uçlarda `401`, başkasının ilanı/teklifi/sohbeti/siparişi veya admin uçları için `403`, engelli hesaplar için `403` yanıtı alır.
* **Responsive Kontrol:** Masaüstü (`1280×800`), tablet (`768×1024`) ve mobil (`390×844`) ekran boyutlarında tüm sayfalar yatay taşma (`scrollWidth <= innerWidth`) olmadan doğrulanmıştır.
