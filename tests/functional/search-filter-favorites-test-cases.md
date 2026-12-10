# Fonksiyonel Test Senaryoları — Arama, Filtreleme, Sıralama ve Favoriler

**Hazırlayan:** Muhammed İkbal Acar  
**Kapsam:** Hafta 2 Çekirdek Geliştirme Modülleri (`GET /api/categories`, `GET /api/listings`, `GET /api/listings/:id`, `/api/favorites/*`, `index.html`, `favorites.html`)

---

## 1. Arama, Filtreleme ve Sıralama Senaryoları

| Test ID | Senaryo Adı | Ön Koşul | Test Adımları | Beklenen Sonuç | Durum |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-SRCH-01** | Ana sayfa varsayılan popülerlik sıralaması | En az 4 aktif ilan mevcut | 1. `index.html` sayfasını aç.<br>2. Sıralama seçeneğini ve ilan kartlarını kontrol et. | İlanlar favori sayısı en yüksekten en düşüğe doğru sıralanır; ilk 3 popüler üründe `🔥 Popüler` rozeti görünür. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-02** | Anahtar kelime ile başlıkta arama | "iPhone 12" başlıklı aktif ilan mevcut | 1. Üst arama çubuğuna `iPhone` yaz.<br>2. "Ara" butonuna bas. | Yalnızca başlığında veya açıklamasında `iPhone` geçen aktif ilanlar listelenir; URL `?q=iPhone` olarak güncellenir ve aktif filtre çipi görünür. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-03** | Anahtar kelime ile açıklamada arama | Açıklamasında "keten kumaş" geçen ilan mevcut | 1. Üst arama çubuğuna `keten` yaz ve ara. | Açıklamasında "keten" geçen ilan sonuçlarda görünür. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-04** | Üst menüden kategori filtreleme | `Elektronik` kategorisinde aktif ilanlar var | 1. Üst kategori barında `Elektronik` linkine tıkla. | Yalnızca `Elektronik` kategorisindeki ilanlar listelenir, başlık `Elektronik İlanları` olur ve ilgili kategori vurgulanır. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-05** | "Tüm Kategoriler" panelinden seçim | Ana sayfa veya `favorites.html` açık | 1. "Tüm Kategoriler" butonuna bas.<br>2. `Kitap & Hobi` seçeneğine tıkla. | Açılır panel kapanır ve yalnızca `Kitap & Hobi` ilanları gösterilir. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-06** | Min ve Max fiyat aralığı filtreleme | Farklı fiyatlarda ilanlar mevcut | 1. Min Fiyat: `1000`, Max Fiyat: `5000` gir.<br>2. "Filtrele" butonuna bas. | Yalnızca `1.000 ₺ <= Fiyat <= 5.000 ₺` aralığındaki ilanlar listelenir. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-07** | Şehir ve ürün durumu kombine filtresi | Ankara'da `LikeNew` ilanlar var | 1. Şehir: `Ankara`, Durum: `Sıfır Gibi` seç.<br>2. "Filtrele" butonuna bas. | Yalnızca Ankara şehrinde ve `LikeNew` durumundaki ilanlar listelenir; iki aktif filtre çipi görünür. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-08** | Fiyat artan / azalan ve en yeni sıralama | Birden fazla ilan mevcut | 1. Sıralamayı `Fiyat: Düşükten Yükseğe` seç.<br>2. `Fiyat: Yüksekten Düşüğe` seç.<br>3. `En Yeni İlanlar` seç. | İlanlar her seçimde ilgili ölçüte göre doğru sırada yeniden listelenir. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-09** | Sonuç bulunamayan filtre durumu | Eşleşmeyen kriter girilir | 1. Arama kutusuna `olmayanurun999` yaz ve ara.<br>2. "Tüm Filtreleri Temizle" butonuna tıkla. | Boş durum ekranı (`Aradığınız kriterlere uygun ilan bulunamadı`) görünür; temizle butonuna basınca tüm ilanlar geri gelir. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-10** | Aktif filtre çipi ile tekil kaldırma | Kategori + Min fiyat aktif | 1. Min fiyat çipindeki `×` butonuna tıkla. | Yalnızca Min fiyat filtresi kalkar, kategori filtresi korunarak sonuçlar güncellenir. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-11** | İlan detay modalı açma/kapatma | İlanlar listelenmiş | 1. Herhangi bir ilan kartına tıkla.<br>2. Başlık, açıklama, satıcı, şehir, favori sayısını incele.<br>3. `ESC` tuşuna bas. | Modal doğru bilgilerle açılır ve `ESC` ile sorunsuz kapanır. | Bekliyor (UI Doğrulandı) |
| **TC-SRCH-12** | Pasif/silinmiş veya engelli satıcı ilanı gizleme | `Status='Sold'` veya `Deleted` ilan mevcut | 1. `GET /api/listings` isteği gönder. | Yalnızca `Status='Active'` ve `IsBanned=0` olan ilanlar döner. | Bekliyor (DB Testi) |

---

## 2. Favoriler ve Favori Sıralama Senaryoları

| Test ID | Senaryo Adı | Ön Koşul | Test Adımları | Beklenen Sonuç | Durum |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-FAV-01** | İlan kartında favori sayısı gösterimi | Favorilenmiş ilanlar mevcut | 1. `index.html` sayfasını aç. | Her ilan kartının sağ altında güncel favori sayısı (`♡ N` veya `♥ N`) görünür. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-02** | Giriş yapmadan favoriye ekleme engeli | Kullanıcı giriş yapmamış | 1. `POST /api/favorites/1` gönder veya karttaki kalp ikonuna tıkla. | API `401 Unauthorized` döner; arayüz kullanıcıyı uyarır ve `login.html` sayfasına yönlendirir. | Bekliyor (DB Testi) |
| **TC-FAV-03** | İlanı favorilere ekleme | Kullanıcı giriş yapmış, ilan favoride değil | 1. Karttaki `♡` butonuna tıkla. | `POST /api/favorites/:id` `201 Created` döner; kalp `♥` olur, favori sayısı `+1` artar ve bildirim görünür. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-04** | İlanı favorilerden çıkarma | Kullanıcı giriş yapmış, ilan favoride | 1. Karttaki `♥` butonuna tekrar tıkla. | `DELETE /api/favorites/:id` `200 OK` döner; kalp `♡` olur ve favori sayısı `-1` azalır. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-05** | Aynı ilanı tekrar favoriye ekleme (idempotent) | İlan zaten favoride | 1. `POST /api/favorites/:id` tekrar çağrılır. | `500` hatası oluşmaz; `200 OK` döner ve favori sayısı mükerrer artmaz. | Bekliyor (DB Testi) |
| **TC-FAV-06** | Detay modalından favori ekleme/çıkarma | Detay modalı açık | 1. Modal içindeki `♡ Favorilere Ekle` butonuna tıkla. | Hem modaldaki favori sayısı hem arka plandaki ilan kartı güncellenir. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-07** | Favorilerim sayfasına yetkisiz erişim | Kullanıcı giriş yapmamış (canlı API aktif) | 1. Doğrudan `favorites.html` adresine git. | `GET /api/favorites` `401` döner ve kullanıcı `login.html` sayfasına yönlendirilir. | Bekliyor (DB Testi) |
| **TC-FAV-08** | Favorilerim listesi ve özel sıralama kaydetme | Kullanıcının en az 3 favori ilanı var | 1. `favorites.html` sayfasını aç.<br>2. 2. ürünü `↑` ile 1. sıraya taşı.<br>3. "Sıralamayı Kaydet" butonuna bas.<br>4. Sayfayı yenile. | `PUT /api/favorites/reorder` `200 OK` döner; sayfa yenilendiğinde yeni sıra (`#1`) korunur. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-09** | Favorilerim sayfasında fiyata/popülerliğe göre sıralama | En az 2 favori ilan var | 1. Sıralama kutusundan `Fiyat: Düşükten Yükseğe` seç. | Favori ürünler fiyata göre artan sırada listelenir; özel taşıma butonları yalnızca `Özel Sıram` modunda görünür. | Bekliyor (UI Doğrulandı) |
| **TC-FAV-10** | Favorilerim sayfasından ürün çıkarma | En az 1 favori ilan var | 1. Bir ürünün "Çıkar" butonuna tıkla. | Ürün listeden kalkar, toplam favori sayacı `-1` güncellenir; liste boşalırsa boş durum ekranı açılır. | Bekliyor (UI Doğrulandı) |
