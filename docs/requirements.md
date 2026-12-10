# Gereksinim Dokümanı (SRS)

**Proje:** İkinci El Ürün Alım-Satım Web Platformu (`ikinciel`)  
**Ders:** Yazılım Kalite Güvence Testi Dönem Projesi  
**Sürüm:** 1.0 (Hafta 1–2 Kapsamı)  
**Ekip:** Ömer Faruk Eral, Muhammed İkbal Acar

---

## 1. Amaç ve Kapsam

Bu doküman, kullanıcıların kullanmadıkları eşyaları güvenli ve hızlı şekilde listeleyebildiği; alıcıların ise kategori, anahtar kelime, fiyat, şehir ve ürün durumuna göre arama/filtreleme yapıp favori listelerini yönetebildiği web tabanlı ikinci el alışveriş platformunun fonksiyonel ve fonksiyonel olmayan gereksinimlerini tanımlar.

### Teknoloji Mimarisi (Muhammed İkbal Acar — Python Flask & Playwright)
- **Backend:** Python 3, **Flask 3** (`backend/flask_app/`), `Werkzeug` şifre özetleme, `itsdangerous` imzalı `HttpOnly` + `SameSite=Strict` çerez oturumu
- **Veritabanı:** `schema.sql` ile birebir uyumlu SQLite geliştirme/test veritabanı (`backend/flask_app/db.py`, `seed.py`) ve SQL Server şeması (`schema.sql`)
- **Frontend:** Semantik HTML5, Modern CSS3 (responsive grid), Vanilla JavaScript (`fetch` API, XSS koruması için `textContent`)
- **Test & Otomasyon:** **Pytest** (fonksiyonel, BVA, güvenlik) ve **Playwright (Chromium)** (UI, E2E, XSS ve responsive testleri)

---

## 2. Kullanıcı Rolleri

| Rol | Açıklama | Temel Yetkiler |
| :--- | :--- | :--- |
| **Ziyaretçi (Guest)** | Giriş yapmamış kullanıcı | İlanları görüntüleme, anahtar kelime/kategori/fiyat/şehir/durum ile arama, sıralama, kayıt olma, giriş yapma |
| **Kullanıcı (`User`)** | Kayıtlı ve giriş yapmış üye | Ziyaretçi yetkileri + profil düzenleme, şifre değiştirme, ilan ekleme/düzenleme/silme, favoriye ekleme/çıkarma, favori sıralama, sepet/ödeme, teklif, sohbet, puanlama, raporlama |
| **Yönetici (`Admin`)** | Platform denetim yöneticisi | Kullanıcı yönetimi ve engelleme, kategori satış raporu, sohbet ve yasaklı kelime denetimi, şikayet/rapor inceleme, popüler ürün takibi |

---

## 3. Fonksiyonel Gereksinimler

### 3.1 Kullanıcı Hesap ve Profil Yönetimi (Ömer Faruk Eral — Hafta 1–2)
- **FR-01 (Kayıt):** Kullanıcı ad soyad, e-posta ve şifre ile kayıt olabilmelidir. Şifreler `bcrypt` (12 tur) ile özetlenerek saklanır.
- **FR-02 (Giriş / Çıkış):** Kayıtlı kullanıcı e-posta ve şifre ile giriş yapabilmeli, oturum `HttpOnly`, `SameSite=Strict` JWT çerezi ile yönetilmeli, engelli (`IsBanned = 1`) hesaplar engellenmelidir.
- **FR-03 (Profil Düzenleme):** Giriş yapmış kullanıcı ad soyad, telefon, şehir ve hakkımda bilgilerini güncelleyebilmeli; e-posta ve rol alanı bu uçtan değiştirilememelidir.
- **FR-04 (Şifre Değiştirme):** Kullanıcı mevcut şifresini doğrulayarak yeni şifre belirleyebilmelidir.

### 3.2 Arama, Filtreleme ve Sıralama Modülü (Muhammed İkbal Acar — Hafta 2)
- **FR-05 (Kategori Listeleme):** Sistem, veritabanındaki kategorileri (`Categories`) ve her kategorideki aktif ilan sayısını (`GET /api/categories`) sunmalıdır.
- **FR-06 (Anahtar Kelime ile Arama):** Kullanıcı üst arama çubuğundan veya filtre alanından ilan başlığı (`Title`) ve açıklaması (`Description`) içinde anahtar kelime ile arama yapabilmelidir (`GET /api/listings?q=...`).
- **FR-07 (Kategori Filtreleme):** Kullanıcı üst kategori menüsünden, "Tüm Kategoriler" açılır panelinden veya filtre çubuğundan seçtiği kategoriye göre ilanları filtreleyebilmelidir (`categoryId`).
- **FR-08 (Fiyat Aralığı Filtreleme):** Kullanıcı minimum (`minPrice`) ve maksimum (`maxPrice`) fiyat girerek ilanları filtreleyebilmelidir. `minPrice > maxPrice` veya negatif fiyat gibi geçersiz girdiler hem istemci hem sunucu tarafında doğrulama hatası (`400 Bad Request`) ile reddedilmelidir.
- **FR-09 (Şehir ve Ürün Durumu Filtreleme):** Kullanıcı şehir (`city`) ve ürün durumu (`New`, `LikeNew`, `Good`, `Fair`) kriterleriyle sonuçları daraltabilmelidir.
- **FR-10 (Sıralama):** İlanlar şu ölçütlere göre sıralanabilmelidir:
  - `popular`: Favori sayısı çoktan aza (varsayılan)
  - `newest`: Yayınlanma tarihi yeniden eskiye
  - `price_asc`: Fiyat artan
  - `price_desc`: Fiyat azalan
- **FR-11 (İlan Detay Görüntüleme):** Kullanıcı herhangi bir ilan kartına tıkladığında ürünün açıklamasını, fiyatını, durumunu, şehrini, satıcı bilgisini ve güncel favori sayısını görebilmelidir (`GET /api/listings/:id`).
- **FR-12 (Yalnızca Aktif İlanlar):** Arama ve listeleme sonuçlarında yalnızca `Status = 'Active'` olan ve satıcısı engelli olmayan (`IsBanned = 0`) ilanlar görünmelidir.

### 3.3 Favoriler ve Favori Sıralama Modülü (Muhammed İkbal Acar — Hafta 2)
- **FR-13 (Favori Sayısı Gösterimi):** Her ilan kartında ve detay görünümünde o ilanı favorisine ekleyen toplam kullanıcı sayısı (`favoriteCount`) görünmelidir.
- **FR-14 (Favoriye Ekleme / Çıkarma):** Giriş yapmış kullanıcı tek tıkla bir ilanı favorilerine ekleyebilmeli (`POST /api/favorites/:listingId`) veya çıkarabilmelidir (`DELETE /api/favorites/:listingId`). Giriş yapmamış kullanıcıya `401 Unauthorized` dönülmeli ve arayüzde girişe yönlendirme yapılmalıdır.
- **FR-15 (Favorilerim Sayfası):** Giriş yapmış kullanıcı `favorites.html` sayfasında tüm favori ilanlarını (`GET /api/favorites`) kendi belirlediği sırayla görebilmelidir.
- **FR-16 (Favori Ürün Sıralama):** Kullanıcı favori listesinde ürünlerin sırasını (yukarı/aşağı taşıyarak) değiştirebilmeli ve yeni sırayı veritabanına (`Favorites.FavoriteOrder` — `PUT /api/favorites/reorder`) kaydedebilmelidir.

### 3.4 Planlanan İleri Modüller (Hafta 3–4 Kapsamı)
- **FR-17 (İlan Yönetimi — Ömer Faruk Eral):** İlan ekleme, düzenleme ve yumuşak silme (`Deleted`).
- **FR-18 (Sepet ve Simüle Ödeme — Muhammed İkbal Acar):** Sepete ekleme/çıkarma ve simüle ödeme akışı.
- **FR-19 (Fiyat Teklifi ve Sohbet):** Satıcı-alıcı teklif ve mesajlaşma sistemi.
- **FR-20 (Satıcı Profili, Puanlama ve Raporlama):** Satıcı profil paylaşımı, sipariş sonrası 1–5 puanlama ve şikayet bildirimi.
- **FR-21 (Admin Paneli — Muhammed İkbal Acar):** Kullanıcı listesi/engelleme, kategori satış raporu, sohbet ve yasaklı kelime denetimi, rapor inceleme.

---

## 4. Veri Doğrulama ve Sınır Değer Kuralları

| Alan | Min | Max | Ek Kural |
| :--- | :--- | :--- | :--- |
| Ad Soyad (`fullName`) | 2 karakter | 100 karakter | Boş olamaz |
| E-posta (`email`) | Geçerli format | 150 karakter | Benzersiz, küçük harfe normalize edilir |
| Şifre (`password`) | 8 karakter | 64 karakter (≤72 byte UTF-8) | En az 1 harf ve 1 rakam |
| Telefon (`phone`) | 10 karakter | 20 karakter | Opsiyonel; yalnızca `0-9`, `+`, `(`, `)`, `-`, boşluk |
| Şehir (`city`) | 0 karakter | 60 karakter | Opsiyonel |
| Hakkımda (`bio`) | 0 karakter | 500 karakter | Opsiyonel |
| Arama Kelimesi (`q`) | 0 karakter | 100 karakter | Parametreli `LIKE` sorgusu ile güvenli arama |
| Fiyat Filtresi (`minPrice`, `maxPrice`) | `0` | `10.000.000` | Sayısal olmalı, `minPrice <= maxPrice` |
| Ürün Durumu (`condition`) | — | — | Whitelist: `New`, `LikeNew`, `Good`, `Fair` |
| Sıralama (`sort`) | — | — | Whitelist: `popular`, `newest`, `price_asc`, `price_desc` |
| Sayfalama (`page`, `limit`) | `page >= 1`, `limit >= 1` | `limit <= 48` | Varsayılan `page = 1`, `limit = 24` |

---

## 5. Fonksiyonel Olmayan Gereksinimler (NFR)

- **NFR-01 (SQL Injection Koruması):** Tüm SQL sorguları parametreli (`?`) şekilde çalıştırılır; dinamik `ORDER BY` değerleri sıkı beyaz liste (whitelist) üzerinden eşlenir.
- **NFR-02 (XSS Koruması):** Kullanıcıdan veya veritabanından gelen tüm metinler DOM'a yalnızca `textContent` ile yazılır; `innerHTML` kullanıcı verisi için kullanılmaz.
- **NFR-03 (Yetkilendirme):** Favori ve profil uç noktaları `require_auth` dekoratörü ile korunur; yetkisiz istekler `401` döner ve arayüz kullanıcıyı `login.html` sayfasına yönlendirir.
- **NFR-04 (Güvenlik Başlıkları):** Flask yanıtlarına `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN` ve `Referrer-Policy` başlıkları eklenir.
- **NFR-05 (Uyumluluk ve Duyarlılık):** Arayüz masaüstü (`≥1200px`), tablet (`768px`) ve mobil (`≤700px`) ekran boyutlarında taşma olmadan kullanılabilir olmalıdır; Chrome, Firefox ve Edge tarayıcılarını destekler.
- **NFR-06 (Performans):** Arama ve filtreleme sorguları `IX_Listings_Category_Price` ve `IX_Listings_CreatedAt` indekslerinden yararlanır.

---

## 6. Hafta 1–2 API Uç Noktaları Özeti

| Yöntem | Uç Nokta | Yetki | Sorumlu | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Herkese açık | Ömer | Yeni kullanıcı kaydı |
| `POST` | `/api/auth/login` | Herkese açık | Ömer | Giriş ve JWT cookie oluşturma |
| `POST` | `/api/auth/logout` | Herkese açık | Ömer | Oturum kapatma |
| `GET` | `/api/users/me` | Kullanıcı | Ömer | Profil bilgisi |
| `PUT` | `/api/users/me` | Kullanıcı | Ömer | Profil güncelleme |
| `PUT` | `/api/users/me/password` | Kullanıcı | Ömer | Şifre değiştirme |
| `GET` | `/api/categories` | Herkese açık | Muhammed İkbal | Kategoriler ve aktif ilan sayıları |
| `GET` | `/api/listings` | Herkese açık | Muhammed İkbal | Arama, filtreleme, sıralama ve sayfalama |
| `GET` | `/api/listings/:id` | Herkese açık | Muhammed İkbal | İlan detayı ve favori bilgisi |
| `GET` | `/api/favorites` | Kullanıcı | Muhammed İkbal | Kullanıcının sıralı favori listesi |
| `POST` | `/api/favorites/:listingId` | Kullanıcı | Muhammed İkbal | İlanı favorilere ekleme |
| `DELETE` | `/api/favorites/:listingId` | Kullanıcı | Muhammed İkbal | İlanı favorilerden çıkarma |
| `PUT` | `/api/favorites/reorder` | Kullanıcı | Muhammed İkbal | Favori ürün sıralamasını güncelleme |
