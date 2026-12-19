# İkinci El Ürün Alım-Satım Web Platformu (`ikinciel`)

**Yazılım Kalite Güvence Testi** dersi dönem projesi kapsamında geliştirilen, **Python Flask**, **SQLite / SQL Server şeması**, **Vanilla HTML/CSS/JS**, **Pytest** ve **Playwright (Chromium)** tabanlı ikinci el alışveriş platformu.

---

## 1. Projenin Amacı ve QA Kapsamı

Kullanıcıların kullanmadıkları ürünleri satışa sunabildiği; alıcıların arama, filtreleme, favori sıralama, fiyat teklifi, satıcıyla sohbet, sepet ve simüle ödeme yapabildiği; yöneticilerin ise platformu denetleyebildiği web uygulamasıdır.

Kalite güvence kapsamında uygulanan test türleri:
* **Fonksiyonel Testler:** Tüm modüller için API ve iş akışı doğrulamaları (`pytest -m functional`)
* **Sınır Değer Analizi (BVA) & Eşdeğerlik Sınıfları:** Kayıt, giriş, ilan CRUD, arama/filtreleme, ödeme ve değerlendirme sınır kontrolleri
* **Güvenlik Testleri:** SQL Injection, XSS (`textContent` & URL şeması), `401`/`403` yetkilendirme, IDOR ve oturum çerezi bayrakları (`pytest -m security`)
* **Arayüz & Çapraz Ekran E2E Testleri:** Playwright (Chromium) ile `1280×800`, `768×1024` ve `390×844` responsive doğrulamaları (`pytest -m e2e`)
* **Regresyon Testleri:** Tüm modüller birleştirildikten sonra koşulan tam test paketi (**117/117 PASS** — bkz. [docs/week4-final-regression-report.md](docs/week4-final-regression-report.md))

---

## 2. Teknoloji Yığını

* **Backend:** Python 3.13+, Flask 3 (`backend/flask_app/`), `Werkzeug` şifre özetleme, `itsdangerous` imzalı `HttpOnly` + `SameSite=Strict` çerez oturumu
* **Veritabanı:** SQLite (`backend/flask_app/db.py`, `schema.sql` ile uyumlu 14 tablo) + SQL Server T-SQL şeması (`schema.sql`)
* **Frontend:** Saf HTML5, CSS3 (responsive grid), Vanilla JavaScript (`frontend/`)
* **Test & Otomasyon:** `pytest`, `pytest-cov`, `playwright` (Chromium)

---

## 3. Uygulanan Modüller ve Sayfalar

### Kullanıcı Tarafı (`10 Sayfa`)
* **Ana Sayfa (`index.html`):** İlan vitrini, anahtar kelime arama, kategori/fiyat/şehir/durum filtreleme, popülerlik/tarih/fiyat sıralaması, sayfalama ve ilan detay modalı.
* **Kimlik Doğrulama & Profil (`login.html`, `register.html`, `profile.html`):** Kayıt, giriş, çıkış, profil düzenleme ve şifre değiştirme.
* **İlan Yönetimi (`my-listings.html`):** İlan ekleme, düzenleme, yumuşak silme (`Deleted`) ve sahiplik kontrolü.
* **Favorilerim (`favorites.html`):** Favori ekleme/çıkarma, favori sayısı gösterimi ve kullanıcının kendi özel sıralamasını (`FavoriteOrder`) kaydetmesi.
* **Fiyat Teklifleri (`offers.html`):** İlana teklif gönderme, gelen teklifleri satıcı olarak kabul/reddetme ve gönderilen teklifleri izleme.
* **Sohbet (`chat.html`):** Alıcı ve satıcı arasında ilan bazlı mesajlaşma (otomatik yasaklı kelime bayraklama entegrasyonlu).
* **Satıcı Profili (`seller.html`):** Satıcı bilgileri, profil paylaşma butonu, aktif ilanlar, satın alma sonrası 1–5 yıldız puanlama ve satıcı/ilan şikayet bildirimi.
* **Sepet & Simüle Ödeme (`cart.html`):** Sepet yönetimi, başarılı/başarısız simüle ödeme, satılmış ürün çakışma kontrolü (`409`) ve sipariş geçmişi.

### Yönetici Paneli (`admin.html` — `Role='Admin'`)
* Özet KPI kartları
* Kullanıcı listesi, arama, rol ve engelleme (`IsBanned`) yönetimi
* Kategori bazlı satış ve ciro raporu
* Kullanıcı sohbetlerini görüntüleme, yasaklı kelime ekleme/silme, sohbet tarama ve ihlalci engelleme
* Şikayet/rapor inceleme (`Open` → `Reviewed` / `Dismissed`)
* Popüler ürün takibi

---

## 4. Kurulum ve Çalıştırma

### Kurulum
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\playwright.exe install chromium
```

### Uygulamayı Başlatma
```powershell
.\.venv\Scripts\python.exe -m backend.flask_app.app
```
Tarayıcıdan `http://127.0.0.1:5000` adresini açabilirsiniz. İlk açılışta kategoriler, örnek kullanıcılar ve demo veriler otomatik oluşturulur.

### Demo Hesapları (`backend/flask_app/seed.py`)
* **Normal Kullanıcı:** `demo@ikinciel.test` / `Test1234`
* **Satıcı Hesapları:** `satici1@ikinciel.test`, `satici2@ikinciel.test`, `satici3@ikinciel.test` / `Satici1234`
* **Admin Hesabı:** `admin@ikinciel.test` / `Admin1234`

### Testleri Çalıştırma
```powershell
# Tüm testler (Fonksiyonel + Güvenlik + Playwright E2E)
.\.venv\Scripts\pytest.exe -v

# Alt kümeler
.\.venv\Scripts\pytest.exe -m functional -v
.\.venv\Scripts\pytest.exe -m security -v
.\.venv\Scripts\pytest.exe -m e2e -v
```

---

## 5. Klasör Yapısı

```text
├── README.md
├── pytest.ini
├── requirements.txt
├── schema.sql
├── docs/
│   ├── requirements.md
│   ├── test-plan.md
│   ├── week3-qa-cross-browser-security.md
│   ├── week4-final-regression-report.md
│   └── seed-demo-listings.sql
├── backend/
│   └── flask_app/
│       ├── __init__.py
│       ├── app.py
│       ├── auth_utils.py
│       ├── db.py
│       ├── seed.py
│       ├── validators.py
│       └── routes/
│           ├── admin.py
│           ├── auth.py
│           ├── cart.py
│           ├── categories.py
│           ├── favorites.py
│           ├── listings.py
│           ├── messages.py
│           ├── offers.py
│           └── sellers.py
├── frontend/
│   ├── index.html, login.html, register.html, profile.html
│   ├── my-listings.html, favorites.html, cart.html
│   ├── offers.html, chat.html, seller.html, admin.html
│   ├── css/style.css
│   ├── img/hero.svg
│   └── js/
└── tests/
    ├── conftest.py
    ├── functional/
    ├── security/
    └── e2e/
```

---

## 6. Ekip
* **Ömer Faruk Eral**
* **Muhammed İkbal Acar**
