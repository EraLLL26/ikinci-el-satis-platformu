# İkinci El Ürün Alım-Satım Web Platformu

**Yazılım Kalite Güvence Testi dersi dönem projesi**

---

## 1. Projenin Amacı

Bu projenin amacı, kullanıcıların kullanmadıkları eşyaları güvenli ve kolay bir şekilde satışa sunabildiği; diğer kullanıcıların ise bu ürünleri inceleyip satın alabildiği veya fiyat teklifi verebildiği web tabanlı bir ikinci el alışveriş platformu geliştirmektir.

Projenin asıl odağı yalnızca yazılım geliştirmek değil, geliştirme süreciyle birlikte yazılım kalite güvence süreçlerini uygulamaktır:

- Tüm işlevler için fonksiyonel testler
- Sınır değer analizi ve eşdeğerlik sınıfları
- Farklı tarayıcı ve ekran boyutları için arayüz testleri
- Temel güvenlik kontrolleri (SQL Injection, XSS, yetkisiz erişim)
- Kritik senaryoların test otomasyonu ile doğrulanması
- Hata düzeltmeleri sonrası regresyon testleri

---

## 2. Kullanıcı Rolleri

- **Kullanıcı:** Alıcı ve satıcı olarak platformu kullanan kayıtlı üye
- **Yönetici:** Kullanıcıları, ilanları, raporları ve içerik denetimini yöneten rol

---

## 3. Temel Modüller ve Özellikler

### 3.1 Kullanıcı Tarafı
- Kayıt, giriş, çıkış ve profil düzenleme
- İlan ekleme, düzenleme, silme
- Anahtar kelime ile arama; kategori ve fiyata göre filtreleme
- Sıralama (fiyat, tarih, favori sayısı vb.)
- Favorilere ekleme/çıkarma ve ilan favori sayısının görünmesi
- Favori ürünleri belirleme ve sıralama
- Sepet ve simüle edilmiş ödeme
- Fiyat teklifi verme (satıcı kabul/red)
- Kullanıcılar arası sohbet
- Satıcı profil ekranı ve profil paylaş butonu
- Satıcı puanlama sistemi
- Satıcı / ilan raporlama (kullanıcıyı bildir)

### 3.2 Admin Paneli
- Kullanıcı işlemleri (görüntüleme, düzenleme, engelleme)
- Kullanıcılar listesi
- Hangi kategoriden ne satıldı raporu
- Kullanıcı sohbetlerini görüntüleme
- Yasaklı (kısıtlı) kelime analizi ve ihlal eden kullanıcıyı engelleme
- Raporlanan ilan ve satıcıları inceleme
- Favori ürün sıralaması / popüler ürün takibi

---

## 4. Görev Dağılımı

| Görev / Gereksinim | Sorumlu | Etiket |
| :--- | :--- | :--- |
| Proje klasör yapısının ve ana sayfa taslağının oluşturulması | ORTAK | `setup` |
| Kullanıcı kayıt, giriş ve profil düzenleme modülünün geliştirilmesi | Ömer Faruk Eral | `development` |
| Kategori ve fiyata göre arama/filtreleme modülünün geliştirilmesi | Muhammed İkbal Acar | `development` |
| İlan ekleme, düzenleme ve silme modülünün geliştirilmesi | Ömer Faruk Eral | `development` |
| Favoriler, simüle edilmiş sepet/ödeme ve temel admin panelinin yapılması | Muhammed İkbal Acar | `development` |
| İlan yönetimi ve sepet akışı için fonksiyonel test senaryolarının yazılması/koşulması | Ömer Faruk Eral | `QA / test` |
| Kullanıcı giriş/kayıt ve filtreleme için sınır değer analizleri ve UI testleri | Muhammed İkbal Acar | `QA / test` |
| Hata (bug) raporlama ve düzeltme sonrası regresyon testlerinin yapılması | Ortak | `QA / test` |

---

## 5. Haftalık Çalışma Planı (4 Hafta)

### Hafta 1 — Kurulum ve Planlama
- Public GitHub reposunun oluşturulması, ilk commit, klasör yapısı
- Gereksinim dokümanı (`docs/requirements.md`) ve test planı taslağı
- Veritabanı şeması ve basit arayüz taslakları
- Kullanıcı kayıt/giriş modülünün başlangıcı

### Hafta 2 — Çekirdek Geliştirme
- Profil düzenleme, ilan arama ve filtreleme modülleri
- Favoriler ve favori sayısı gösterimi, sıralama özelliği
- Her modül için test senaryolarının yazılması ve manuel testlerin başlaması

### Hafta 3 — İleri Özellikler ve Test Tasarımı
- Sepet, simüle ödeme, teklif sistemi
- Admin paneli: kullanıcı listesi, kategori satış raporu, sohbet görüntüleme, yasaklı kelime analizi, kullanıcı engelleme
- Satıcı profili, puanlama, profil paylaşma, şikayet/raporlama
- Sınır değer analizleri, tarayıcı (Chrome, Firefox, Edge) testleri
- Temel güvenlik testleri

### Hafta 4 — Otomasyon, Regresyon ve Teslim
- Kritik senaryoların test otomasyonu (kayıt → giriş, ilan ekleme, arama, sepet → ödeme, yetkisiz erişim)
- Hata düzeltmeleri ve regresyon testleri
- Test özet raporu (toplam test, geçen/kalan, hata sayısı ve önem dağılımı)
- README ve dokümanların güncellenmesi, final demo

---

## 6. Kalite Güvence Kapsamı

| Test Türü | Açıklama |
| :--- | :--- |
| Fonksiyonel test | Tüm modüller için test senaryoları (ID, ön koşul, adımlar, beklenen/gerçekleşen sonuç) |
| Sınır değer analizi | Şifre uzunluğu, fiyat, başlık uzunluğu, görsel boyutu |
| Arayüz testi | Farklı tarayıcı ve ekran boyutları |
| Güvenlik testi | SQL Injection, XSS, yetkisiz erişim, şifre saklama |
| Test otomasyonu | Kritik senaryolar için otomatik testler |
| Regresyon testi | Hata düzeltmeleri sonrası sistemin kararlılığı |

---

## 7. Klasör Yapısı

```text
├── README.md
├── docs/
│   ├── requirements.md
│   └── test-plan.md
├── backend/
├── frontend/
└── tests/
    ├── functional/
    ├── e2e/
    └── security/
```

---

## 8. Ekip

- Ömer Faruk Eral
- Muhammed İkbal Acar
