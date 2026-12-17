# Yazılım Kalite Güvence ve Test Planı

**Proje:** İkinci El Ürün Alım-Satım Web Platformu (`ikinciel`)  
**Ders:** Yazılım Kalite Güvence Testi  
**Sürüm:** 1.0 (Hafta 1–2)  
**Hazırlayan:** Muhammed İkbal Acar (Ekip: Ömer Faruk Eral, Muhammed İkbal Acar)

---

## 1. Test Planının Amacı

Bu test planı, `ikinciel` platformunun tüm geliştirme aşamalarında yazılım kalite güvence (SQA) süreçlerini sistematik biçimde yürütmek, kritik hataları erken aşamada yakalamak ve hata düzeltmeleri sonrası sistem kararlılığını doğrulamak amacıyla hazırlanmıştır.

---

## 2. Test Kapsamı

### Kapsam Dahilindeki Modüller (Hafta 1–2)
1. **Kimlik Doğrulama ve Profil Modülü:** Kayıt, giriş, çıkış, profil güncelleme, şifre değiştirme (Sınır değer ve güvenlik testleri).
2. **Arama, Filtreleme ve Sıralama Modülü:** Anahtar kelime arama, kategori, min/max fiyat, şehir, ürün durumu, popülerlik/tarih/fiyat sıralaması, sayfalama ve boş sonuç durumları.
3. **Favoriler Modülü:** Favori sayısı gösterimi, favoriye ekleme/çıkarma, yetkisiz erişim kontrolü, favorilerim listesi ve özel favori sıralama (`FavoriteOrder`).
4. **Arayüz (UI) ve Duyarlılık:** Masaüstü (`1280x800`), tablet (`768x1024`) ve mobil (`390x844`) görünümler.

### Sonraki Fazlara Bırakılan Kapsam (Hafta 3–4)
- İlan ekleme/düzenleme/silme CRUD akışları (Ömer Faruk Eral)
- Sepet, simüle ödeme, fiyat teklifi, sohbet, satıcı puanlama, raporlama ve Admin paneli
- Uçtan uca (E2E) test otomasyonu ve final regresyon raporu

---

## 3. Test Türleri ve Teknikleri

| Test Türü | Amaç | Uygulama Yöntemi | Sorumlu |
| :--- | :--- | :--- | :--- |
| **Fonksiyonel Test** | Gereksinimlerin doğru çalıştığını doğrulama | Manuel test senaryoları (`tests/functional/`) + Flask `test_client` API testleri (`pytest`) | Ortak |
| **Sınır Değer Analizi (BVA) & Eşdeğerlik Sınıfları (EP)** | Girdi uç noktalarındaki hataları yakalama | Kayıt/giriş ve filtreleme doğrulama kuralları (`backend/flask_app/validators.py`) + otomatik `pytest` paketi (`test_sinir_degerleri.py`) | Muhammed İkbal Acar |
| **Arayüz (UI) ve Çapraz Tarayıcı Testi** | Görsel tutarlılık, erişilebilirlik ve mobil uyum | **Playwright (Chromium)** responsive/UI testleri (`test_arayuz_playwright.py`) + 3 ekran boyutu kontrolü | Muhammed İkbal Acar |
| **Güvenlik Testi** | SQLi, XSS, yetkisiz erişim (`401`), IDOR önlemleri | `tests/security/test_arama_favori_guvenlik.py` + Playwright XSS doğrulaması | Ortak |
| **Test Otomasyonu** | Kritik akışların tekrarlanabilir doğrulanması | **Pytest** + **Playwright** (`pytest -v`) | Ortak |
| **Regresyon Testi** | Hata düzeltmesi sonrası mevcut özelliklerin bozulmadığını doğrulama | Her PR/merge öncesinde kritik senaryo ve otomatik testlerin yeniden koşulması | Ortak |

---

## 4. Test Ortamı

- **Sunucu:** Python 3.11+ & Flask 3 (`python -m backend.flask_app.app`, varsayılan `http://127.0.0.1:5000`)
- **Veritabanı:** `schema.sql` ile uyumlu SQLite (testlerde her koşum için izole `tmp_path` DB)
- **Tarayıcı Otomasyonu:** Playwright (Chromium headless)
- **Otomatik Test Komutları:**
  - Tüm testler (API + BVA + Güvenlik + Playwright E2E): `pytest -v`
  - Sadece fonksiyonel & BVA: `pytest -m functional -v`
  - Sadece güvenlik: `pytest -m security -v`
  - Sadece Playwright UI/E2E: `pytest -m e2e -v`

---

## 5. Giriş ve Çıkış Kriterleri

### Giriş Kriterleri (Entry Criteria)
- İlgili modül kodu ilgili geliştirici dalında (`Muhammed-İkbal` / `omer`) derlenir ve çalışır durumda olmalıdır.
- Veritabanı şeması (`schema.sql`) ve gerekli `.env` ayarları (`JWT_SECRET`, DB bağlantısı) hazır olmalıdır.
- Gereksinim dokümanı ve test senaryoları yazılmış olmalıdır.

### Çıkış Kriterleri (Exit Criteria)
- Tüm **Kritik (P1)** ve **Yüksek (P2)** önem dereceli hatalar kapatılmış ve regresyon testiyle doğrulanmış olmalıdır.
- Planlanan fonksiyonel ve sınır değer test senaryolarının en az **%95**'i geçmiş (`PASS`) olmalıdır.
- Güvenlik kontrollerinde (SQLi, XSS, yetkisiz erişim) açık bulunmamalıdır.

---

## 6. Hata (Bug) Önem Dereceleri ve Raporlama Formatı

| Derece | Tanım | Örnek |
| :--- | :--- | :--- |
| **Kritik (Blocker/P1)** | Uygulama çöküyor, veri kaybı veya güvenlik açığı var | SQL Injection, giriş yapmadan favori/profil değiştirme |
| **Yüksek (Major/P2)** | Temel işlev çalışmıyor, geçici çözüm yok | Fiyat filtresi yanlış sonuç döndürüyor, favori kaydedilmiyor |
| **Orta (Minor/P3)** | İşlev çalışıyor ancak doğrulama veya kullanıcı deneyimi hatalı | `minPrice > maxPrice` uyarısı net değil |
| **Düşük (Trivial/P4)** | Kozmetik, yazım hatası veya küçük hizalama sorunu | Mobil görünümde ufak boşluk dengesizliği |

Her hata şu alanlarla raporlanır: `Bug ID`, `Başlık`, `Önem Derecesi`, `Modül`, `Tekrarlama Adımları`, `Beklenen Sonuç`, `Gerçekleşen Sonuç`, `Ekran Görüntüsü / Log`, `Durum`.

---

## 7. Haftalık Test ve Kalite Güvence Takvimi

| Hafta | Hedef Çıktılar | Durum |
| :--- | :--- | :--- |
| **Hafta 1** | Klasör yapısı, `docs/requirements.md`, `docs/test-plan.md`, DB şeması, temel arayüz | Tamamlandı |
| **Hafta 2** | Arama/filtreleme/sıralama ve favoriler geliştirme; fonksiyonel test senaryoları; kayıt/giriş ve filtreleme BVA + birim testleri | Tamamlandı |
| **Hafta 3** | Sepet, ödeme, admin paneli geliştirme; çapraz tarayıcı testleri; temel güvenlik test koşumu | Planlandı |
| **Hafta 4** | E2E test otomasyonu, hata düzeltme, regresyon koşumu ve final test özet raporu | Planlandı |
