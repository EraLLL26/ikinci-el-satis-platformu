# Sınır Değer Analizi (BVA), Eşdeğerlik Sınıfları (EP) ve UI Test Kontrol Listesi

**Hazırlayan:** Muhammed İkbal Acar  
**Görev:** Kullanıcı giriş/kayıt ve filtreleme için sınır değer analizleri ve UI testleri (`README.md` Bölüm 4)

---

## 1. Kayıt, Giriş ve Profil Modülü — Sınır Değer Analizi (`backend/flask_app/validators.py`)

| Alan | Kural | Geçersiz Alt Sınır | Geçerli Alt Sınır | Geçerli Üst Sınır | Geçersiz Üst Sınır | Beklenen API Yanıtı |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ad Soyad (`fullName`)** | 2–100 karakter | `""`, `"A"` (1 kar.) | `"Al"` (2 kar.) | 100 karakter metin | 101 karakter metin | Geçersiz: `400` + `errors.fullName` |
| **E-posta (`email`)** | Geçerli format, ≤150 kar. | `""`, `"ali@"`, `"ali.com"` | `"a@b.co"` | 150 karakter geçerli e-posta | 151 karakter e-posta | Geçersiz: `400` + `errors.email` |
| **Şifre (`password`)** | 8–64 kar., en az 1 harf + 1 rakam, ≤72 byte | `"Abc1234"` (7 kar.), `"abcdefgh"` (rakam yok), `"12345678"` (harf yok) | `"Abc12345"` (8 kar.) | `"A1" + "a"*62` (64 kar.) | `"A1" + "a"*63` (65 kar.) veya 40 adet 2-byte UTF-8 karakter (>72 byte) | Geçersiz: `400` + `errors.password` |
| **Telefon (`phone`)** | Opsiyonel; doluysa 10–20 kar., `[0-9+\s()-]` | `"053212345"` (9 kar.), `"0532abcdef"` (harf var) | `"0532123456"` (10 kar.) | `"+90 (532) 123-45-678"` (20 kar.) | 21 karakter numara | Geçersiz: `400` + `errors.phone` |
| **Şehir (`city`)** | Opsiyonel; ≤60 kar. | — | `""` (0 kar.) | 60 karakter metin | 61 karakter metin | Geçersiz: `400` + `errors.city` |
| **Hakkımda (`bio`)** | Opsiyonel; ≤500 kar. | — | `""` (0 kar.) | 500 karakter metin | 501 karakter metin | Geçersiz: `400` + `errors.bio` |

### Eşdeğerlik Sınıfları (Kayıt / Giriş)
- **EP-AUTH-1 (Geçerli):** Yeni e-posta + kurallara uygun ad soyad ve şifre → `201 Created`.
- **EP-AUTH-2 (Mükerrer E-posta):** Sistemde kayıtlı e-posta (büyük/küçük harf varyasyonu dahil, örn. `ALI@TEST.COM`) → `409 Conflict`.
- **EP-AUTH-3 (Hatalı Kimlik):** Yanlış şifre veya kayıtlı olmayan e-posta → aynı genel mesajla `401 Unauthorized` (kullanıcı varlığı sızdırılmaz).
- **EP-AUTH-4 (Engelli Hesap):** `IsBanned = 1` kullanıcı → `403 Forbidden`.

---

## 2. Arama, Filtreleme ve Favori Sıralama — Sınır Değer Analizi (`backend/flask_app/validators.py`)

| Parametre | Kural | Geçersiz Alt / Hatalı | Geçerli Alt Sınır | Geçerli Üst Sınır | Geçersiz Üst Sınır | Beklenen Yanıt |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`minPrice`** | `0` – `10.000.000` (en fazla 2 ondalık) | `-0.01`, `-1`, `"abc"`, `"10.123"` | `0`, `0.01` | `10000000` | `10000000.01` | Geçersiz: `400` + `errors.minPrice` |
| **`maxPrice`** | `0` – `10.000.000` (en fazla 2 ondalık) | `-1`, `"xyz"` | `0`, `0.01` | `10000000` | `10000000.01` | Geçersiz: `400` + `errors.maxPrice` |
| **`minPrice` vs `maxPrice`** | `minPrice <= maxPrice` | `minPrice=5000, maxPrice=4999` | `minPrice=5000, maxPrice=5000` (eşitlik geçerli) | `minPrice=0, maxPrice=10000000` | `minPrice=100, maxPrice=0` | Geçersiz: `400` ("Minimum fiyat, maksimum fiyattan büyük olamaz.") |
| **Arama (`q`)** | 0–100 karakter | — | `""` (0 kar.), `"a"` (1 kar.) | 100 karakter metin | 101 karakter metin | Geçersiz: `400` + `errors.q` |
| **Kategori (`categoryId`)** | Pozitif tam sayı | `0`, `-1`, `"1.5"`, `"elek"` | `1` | Mevcut en büyük `CategoryId` | SQLi metni (`"1 OR 1=1"`) | Geçersiz: `400` + `errors.categoryId` |
| **Şehir (`city`)** | 0–60 karakter | — | `""` | 60 karakter metin | 61 karakter metin | Geçersiz: `400` + `errors.city` |
| **Ürün Durumu (`condition`)** | Whitelist (`New`, `LikeNew`, `Good`, `Fair`) | `"Used"`, `"Broken"` | `"New"` | `"Fair"` | — | Geçersiz: `400` + `errors.condition` |
| **Sıralama (`sort`)** | Whitelist (`popular`, `newest`, `price_asc`, `price_desc`) | `"price; DROP TABLE"`, `"random"` | `"popular"` | `"price_desc"` | — | Geçersiz: `400` + `errors.sort` |
| **Sayfa (`page`)** | `1` – `1000` tam sayı | `0`, `-1`, `"abc"` | `1` | `1000` | `1001` | Geçersiz: `400` + `errors.page` |
| **Limit (`limit`)** | `1` – `48` tam sayı | `0`, `-5` | `1` | `48` | `49` | Geçersiz: `400` + `errors.limit` |
| **Favori Sıra (`listingIds`)** | 1–200 benzersiz pozitif tam sayı | `[]`, `[1, 1]`, `[0]`, `["a"]` | `[1]` (1 eleman) | 200 benzersiz ID | 201 eleman | Geçersiz: `400` + `errors.listingIds` |

---

## 3. Arayüz (UI) ve Duyarlılık Test Kontrol Listesi

| ID | Kontrol Maddesi | Ekran Boyutu / Tarayıcı | Beklenen Sonuç |
| :--- | :--- | :--- | :--- |
| **UI-01** | Üst bar (logo, arama kutusu, aksiyon butonları, kategori barı) yatay taşma olmadan hizalanır | Masaüstü (`1280×800`) | Taşma yok, arama kutusu esnek genişler. |
| **UI-02** | Filtre paneli 7 sütunlu tek satırda düzgün görünür | Masaüstü (`1280×800`) | Tüm etiket ve giriş alanları hizalı. |
| **UI-03** | Tablet görünümünde filtre paneli 3 sütuna geçer, kartlar düzenli ızgarada kalır | Tablet (`768×1024`) | Kesilme veya üst üste binme yok. |
| **UI-04** | Mobil görünümde arama kutusu ikinci satıra iner, ürün ızgarası 2 sütunlu olur | Mobil (`390×844`) | Yatay kaydırma çubuğu (`overflow-x`) oluşmaz. |
| **UI-05** | `favorites.html` satırları mobilde taşmadan alt satıra düzenli kırılır | Mobil (`390×844`) | Sıra numarası, fiyat, `↑/↓` ve `Çıkar` butonları kolayca dokunulabilir. |
| **UI-06** | İlan detay modalı mobilde tek sütuna düşer ve dikey kaydırılabilir | Mobil (`390×844`) | Kapatma (`✕`) ve Favori butonu görünür ve erişilebilir. |
| **UI-07** | Geçersiz fiyat aralığında (`Min > Max`) hata kutusu görünür ve okunaklıdır | Tüm boyutlar | Kırmızı uyarı kutusunda net Türkçe mesaj görünür. |
| **UI-08** | Arama kutusuna `<script>alert(1)</script>` yazıldığında kod çalışmaz | Tüm tarayıcılar | Metin düz karakter olarak `textContent` ile gösterilir. |
| **UI-09** | Klavye navigasyonu: İlan kartlarına `Tab` ile gidilip `Enter` ile detay modalı açılır, `ESC` ile kapanır | Chrome / Firefox / Edge | Fare kullanmadan erişilebilir. |
