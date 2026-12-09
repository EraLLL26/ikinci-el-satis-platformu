# Sistem Gereksinimleri (Requirements)

## 1. Fonksiyonel Gereksinimler

### 1.1 Kullanıcı Yönetimi
- **FR-01:** Kullanıcı; ad, soyad, geçerli e-posta ve en az 8 karakterli şifre ile kayıt olabilmelidir.
- **FR-02:** Kayıtlı kullanıcı e-posta ve şifre ile giriş yapabilmeli, oturumu kapatabilmelidir.
- **FR-03:** Giriş yapan kullanıcı profil bilgilerini güncelleyebilmelidir.

### 1.2 İlan (Ürün) Yönetimi
- **FR-04:** Giriş yapan kullanıcı başlık (5–100 karakter), açıklama, kategori, fiyat (> 0), ürün durumu ve görsel ile ilan ekleyebilmelidir.
- **FR-05:** Kullanıcı yalnızca kendi eklediği ilanları düzenleyebilmeli veya silebilmelidir.

### 1.3 Arama, Filtreleme ve Sıralama
- **FR-06:** Kullanıcılar anahtar kelime ile ilan arayabilmelidir.
- **FR-07:** İlanlar kategori ve fiyat aralığına göre filtrelenebilmeli; fiyat, tarih ve favori sayısına göre sıralanabilmelidir.

### 1.4 Favoriler, Sepet, Teklif ve İletişim
- **FR-08:** Kullanıcılar ilanları favorilerine ekleyip çıkarabilmeli; her ilanın toplam favori sayısı görünmelidir.
- **FR-09:** Alıcılar sepete ürün ekleyip simüle edilmiş ödeme adımıyla sipariş oluşturabilmelidir.
- **FR-10:** Alıcılar satıcıya fiyat teklifi gönderebilmeli; satıcı teklifi kabul veya reddedebilmelidir.
- **FR-11:** Kullanıcılar arası mesajlaşma, satıcı puanlama, profil paylaşma ve ilan/satıcı raporlama yapılabilmelidir.

### 1.5 Admin Paneli
- **FR-12:** Yönetici kullanıcıları listeleyebilmeli, düzenleyebilmeli ve engelleyebilmelidir.
- **FR-13:** Yönetici kategori bazlı satış raporlarını, raporlanan ilanları ve kullanıcı sohbetlerini görüntüleyebilmelidir.
- **FR-14:** Sistem yasaklı kelime analizi yaparak ihlal eden kullanıcıların engellenmesine olanak tanımalıdır.

## 2. Fonksiyonel Olmayan Gereksinimler
- **NFR-01 (Güvenlik):** Şifreler veritabanında hashlenerek saklanmalı; SQL Injection ve XSS saldırılarına karşı girdi doğrulaması yapılmalıdır.
- **NFR-02 (Yetkilendirme):** Giriş yapmamış kullanıcılar ilan ekleme, profil ve admin sayfalarına erişememelidir.
- **NFR-03 (Uyumluluk):** Arayüz Chrome, Firefox ve Edge tarayıcılarında; masaüstü ve mobil ekranlarda düzgün görüntülenmelidir.