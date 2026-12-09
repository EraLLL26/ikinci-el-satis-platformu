# Yazılım Test Planı (Test Plan)

## 1. Amaç ve Kapsam
Bu belge, İkinci El Ürün Alım-Satım Web Platformu'nun fonksiyonel doğruluğunu, arayüz tutarlılığını ve temel güvenliğini doğrulamak için uygulanacak test stratejisini tanımlar.

## 2. Test Türleri
- **Fonksiyonel Testler:** `docs/requirements.md` içindeki tüm FR maddelerinin kara kutu (black-box) test senaryolarıyla doğrulanması.
- **Sınır Değer Analizi:** Şifre uzunluğu (7, 8, 9 karakter), fiyat (-1, 0, 1 TL), başlık uzunluğu (4, 5, 100, 101 karakter) ve görsel boyutu kontrolleri.
- **Arayüz (UI) Testleri:** Chrome, Firefox, Edge tarayıcıları ile mobil/masaüstü ekran uyumluluğu.
- **Güvenlik Testleri:** Yetkisiz sayfa erişimi, temel SQL Injection, XSS ve şifre saklama kontrolü.
- **Test Otomasyonu & Regresyon:** Kritik akışların (kayıt/giriş, ilan ekleme, arama, sepet/ödeme) otomatize edilmesi ve hata düzeltmeleri sonrası tekrar koşulması.

## 3. Test Ortamı ve Araçlar
- **API Testleri:** Postman
- **Hata Takibi ve Görev Yönetimi:** GitHub Issues & GitHub Projects
- **Test Klasörleri:** `tests/functional/`, `tests/e2e/`, `tests/security/`

## 4. Görev Paylaşımı (Çapraz Test)
- **Ömer Faruk Eral:** İlan yönetimi ve sepet/ödeme akışı fonksiyonel testleri.
- **Muhammed İkbal Acar:** Kullanıcı kayıt/giriş ve arama/filtreleme sınır değer analizleri ve UI testleri.
- **Ortak:** Hata (bug) raporlama ve regresyon testleri.

## 5. Çıkış Kriterleri (Exit Criteria)
- Kritik (Critical/High) öncelikli açık hata (bug) kalmaması.
- Planlanan test senaryolarının en az %90'ının başarıyla (Pass) geçmesi.