# Playwright Uçtan Uca (E2E) ve Arayüz (UI) Test Otomasyonu

`tests/e2e/test_arayuz_playwright.py` ve `tests/e2e/test_sepet_admin_playwright.py` dosyaları **Python + Pytest + Playwright (Chromium)** kullanarak canlı Flask sunucusu üzerinde aşağıdaki kritik akışları otomatik doğrular:

1. Ana sayfa yükleme, popülerlik sıralaması ve girişsiz üst menü görünümü
2. Anahtar kelime arama, kategori filtresi, aktif filtre çipleri ve `Min > Max` fiyat sınır hatası
3. İlan detay modalı açma ve `ESC` ile kapatma
4. Giriş yapmadan favoriye ekleme ve `favorites.html` erişim engeli (`login.html` yönlendirmesi)
5. Tam kullanıcı akışı: Kayıt → Giriş → Favori Ekleme → `favorites.html` özel sıralama (`↑`) ve kaydetme → Sayfa yenileme kalıcılığı → Çıkış
6. Arama kutusu XSS payload güvenlik doğrulaması
7. Masaüstü (`1280×800`), Tablet (`768×1024`) ve Mobil (`390×844`) yatay taşma kontrolü

### Çalıştırma
```powershell
pytest -m e2e -v
```
