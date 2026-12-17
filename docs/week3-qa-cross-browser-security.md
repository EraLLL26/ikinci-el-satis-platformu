# Hafta 3 Kalite Güvence, Güvenlik ve Çapraz Tarayıcı Test Raporu

**Hazırlayan:** Muhammed İkbal Acar  
**Kapsam:** Sepet & Simüle Ödeme (`feature/sepet-ve-odeme`), Admin Paneli (`feature/admin-paneli`), Güvenlik ve Arayüz Testleri

---

## 1. Sepet & Simüle Ödeme Test Senaryoları

| Test ID | Senaryo | Beklenen Sonuç | Otomasyon Karşılığı |
| :--- | :--- | :--- | :--- |
| **TC-CART-01** | İlanı sepete ekleme & mükerrer ekleme kontrolü | İlk ekleme `201`, ikinci ekleme idempotent `200` (ikinci el: adet=1) | `test_sepet_ve_odeme.py` |
| **TC-CART-02** | Satıcının kendi ilanını sepete ekleme engeli | `400 Bad Request` ("Kendi ilanınızı sepete ekleyemezsiniz.") | `test_sepet_ve_odeme.py` |
| **TC-CART-03** | Ödeme formu sınır değer analizi (kart 15/16/17, AA/YY, CVV, adres 9/10/301) | Geçersiz sınırlar `400` + alan bazlı hata mesajı | `test_odeme_formu_sinir_degerleri` |
| **TC-CART-04** | Simüle ödeme başarısız (`fail`) akışı | `402`, `PaymentStatus='Failed'` kaydı oluşur, ilanlar `Active` ve sepet korunur | `test_bos_sepet_ve_basarisiz_odeme_simulasyonu` |
| **TC-CART-05** | Simüle ödeme başarılı (`success`) akışı & fiyat manipülasyonu engeli | Sunucu DB fiyatını hesaplar, `201`, ilanlar `Sold` olur, sepet boşalır, sipariş geçmişinde görünür | `test_basarili_odeme_ilanlari_satildi_yapar` |
| **TC-CART-06** | Sepetteki ürün ödeme öncesi satılırsa çakışma kontrolü | `409 Conflict` + `unavailableIds` | `test_sepet_admin_guvenlik.py` |

---

## 2. Admin Paneli & Güvenlik Test Senaryoları

| Test ID | Senaryo | Beklenen Sonuç | Otomasyon Karşılığı |
| :--- | :--- | :--- | :--- |
| **TC-ADM-01** | Girişsiz kullanıcının `/api/admin/*` erişimi | `401 Unauthorized` + `admin.html` → `login.html` yönlendirmesi | `test_sepet_admin_guvenlik.py`, `test_sepet_admin_playwright.py` |
| **TC-ADM-02** | Normal kullanıcının (`Role='User'`) `/api/admin/*` erişimi | Tüm uçlarda `403 Forbidden`, `admin.html` 403 ekranı | `test_sepet_admin_guvenlik.py`, `test_sepet_admin_playwright.py` |
| **TC-ADM-03** | Kullanıcı listesi, arama, düzenleme, engelleme / engel kaldırma | Engellenen kullanıcı mevcut oturumda `403` alır ve tekrar giriş yapamaz | `test_admin_paneli.py`, `test_sepet_admin_guvenlik.py` |
| **TC-ADM-04** | Admin'in kendini engelleme veya rolünü düşürme engeli | `400 Bad Request` | `test_admin_paneli.py` |
| **TC-ADM-05** | Kategori bazlı satış raporu doğrulaması | Tamamlanan simüle ödeme sonrası ilgili kategoride adet ve ciro anında artar | `test_admin_paneli.py` |
| **TC-ADM-06** | Sohbet görüntüleme, yasaklı kelime ekleme/silme, tarama ve ihlalci engelleme | İhlalli mesajlar işaretlenir (`IsFlagged=1`) ve gönderen kullanıcı tek tıkla engellenir | `test_admin_paneli.py`, `test_sepet_admin_playwright.py` |
| **TC-ADM-07** | Şikayet/rapor inceleme (`Open` → `Reviewed` / `Dismissed`) ve popüler ürün takibi | Durum güncellenir, popüler ürünler favori sayısına göre azalan sıralanır | `test_admin_paneli.py` |

---

## 3. Çapraz Tarayıcı ve Ekran Boyutu Kontrol Matrisi

| Tarayıcı / Motor | Masaüstü (`1280×800`) | Tablet (`768×1024`) | Mobil (`390×844`) | Doğrulama Yöntemi |
| :--- | :---: | :---: | :---: | :--- |
| **Chromium (Chrome / Edge motoru)** | PASS | PASS | PASS | Playwright E2E otomatik doğrulama (`test_arayuz_playwright.py`, `test_sepet_admin_playwright.py`) |
| **Microsoft Edge (Chromium)** | PASS (uyumlu) | PASS (uyumlu) | PASS (uyumlu) | Standart CSS Grid / Flexbox, standart Fetch API |
| **Mozilla Firefox** | Manuel kontrol listesi hazır | Manuel kontrol listesi hazır | Manuel kontrol listesi hazır | `scrollbar-width: none` ve standart HTML5 form öznitelikleri eklendi |
