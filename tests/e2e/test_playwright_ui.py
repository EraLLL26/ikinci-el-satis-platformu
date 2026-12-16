"""Playwright (Chromium) Uçtan Uca (E2E), Arayüz (UI), Güvenlik (XSS) ve Responsive Testleri."""

from __future__ import annotations

import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture()
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = context.new_page()
    yield pg
    context.close()


def test_homepage_loads_popular_listings_and_guest_header(page, live_server_url: str):
    page.goto(f"{live_server_url}/index.html")
    page.wait_for_selector("#product-grid .item")

    assert page.locator("#product-grid .item").count() == 12
    assert "12 ilan bulundu" in page.locator("#result-count").inner_text()
    # Girişsiz kullanıcı Favorilerim butonunu görmemeli
    assert page.locator("a.btn-fav-nav").count() == 0
    assert page.locator("a", has_text="Giriş Yap").is_visible()


def test_search_category_filter_and_min_max_bva_validation(page, live_server_url: str):
    page.goto(f"{live_server_url}/index.html")
    page.wait_for_selector("#product-grid .item")

    # 1. BVA: minPrice > maxPrice hata mesajı
    page.fill("#filter-min-price", "20000")
    page.fill("#filter-max-price", "5000")
    page.click("#apply-filter-btn")
    err_box = page.locator("#filter-error")
    assert err_box.is_visible()
    assert "büyük olamaz" in err_box.inner_text()

    # 2. Temizle ve Elektronik kategorisi seç
    page.click("#clear-filter-btn")
    page.select_option("#filter-category", "1")
    page.wait_for_function("document.querySelectorAll('#product-grid .item').length === 3")
    assert page.locator(".filter-chip", has_text="Elektronik").is_visible()

    # 3. Anahtar kelime arama (iPhone)
    page.fill("#search-input", "iPhone")
    page.click("#search-form button[type='submit']")
    page.wait_for_function("document.querySelectorAll('#product-grid .item').length === 1")
    assert "iPhone 12" in page.locator("#product-grid .item-title").first.inner_text()


def test_listing_detail_modal_open_and_close_with_esc(page, live_server_url: str):
    page.goto(f"{live_server_url}/index.html")
    page.wait_for_selector("#product-grid .item")

    page.locator("#product-grid .item").first.click()
    modal = page.locator("#listing-modal")
    expect(modal).to_be_visible()
    assert page.locator("#modal-title").inner_text().strip() != ""
    # Girişsiz kullanıcıya 'Giriş Yap ve Favorile' yazmalı
    expect(page.locator("#modal-fav-btn")).to_contain_text("Giriş Yap")

    page.keyboard.press("Escape")
    expect(modal).to_be_hidden()


def test_guest_cannot_favorite_or_access_favorites_page(page, live_server_url: str):
    # 1. Doğrudan favorites.html açılınca login.html'e yönlendirmeli
    page.goto(f"{live_server_url}/favorites.html")
    page.wait_for_url("**/login.html")

    # 2. Ana sayfada girişsiz kalp tıklanınca login.html'e yönlendirmeli
    page.goto(f"{live_server_url}/index.html")
    page.wait_for_selector("#product-grid .item-fav-btn")
    page.locator("#product-grid .item-fav-btn").first.click()
    page.wait_for_url("**/login.html")


def test_full_auth_favorite_reorder_and_logout_flow(page, live_server_url: str):
    # 1. Yeni kullanıcı kaydı
    page.goto(f"{live_server_url}/register.html")
    page.fill("#fullName", "Playwright Test Kullanıcısı")
    page.fill("#email", "pwuser@ikinciel.test")
    page.fill("#password", "GucluSifre1")
    page.fill("#password2", "GucluSifre1")
    page.click("#submit-btn")
    page.wait_for_url("**/login.html", timeout=5000)

    # 2. Giriş yap
    page.fill("#email", "pwuser@ikinciel.test")
    page.fill("#password", "GucluSifre1")
    page.click("#submit-btn")
    page.wait_for_url("**/index.html")
    page.wait_for_selector("a.btn-fav-nav")

    # 3. İki farklı ilanı favoriye ekle
    page.wait_for_selector("#product-grid .item")
    first_title = page.locator("#product-grid .item-title").nth(0).inner_text()
    second_title = page.locator("#product-grid .item-title").nth(1).inner_text()

    page.locator("#product-grid .item-fav-btn").nth(0).click()
    page.wait_for_selector("#product-grid .item-fav-btn.active")
    page.locator("#product-grid .item-fav-btn").nth(1).click()
    page.wait_for_function("document.querySelectorAll('#product-grid .item-fav-btn.active').length === 2")

    # 4. Favorilerim sayfasına git ve 2. sıradakini 1. sıraya taşı + kaydet
    page.click("a[href='favorites.html']")
    page.wait_for_url("**/favorites.html")
    page.wait_for_selector(".fav-row")
    assert page.locator(".fav-row").count() == 2
    assert page.locator(".fav-row .fav-title").nth(0).inner_text() == first_title
    assert page.locator(".fav-row .fav-title").nth(1).inner_text() == second_title

    page.locator(".fav-row").nth(1).locator("button[title='Yukarı taşı']").click()
    page.click("#save-order-btn")
    expect(page.locator("#fav-alert.alert-success")).to_be_visible()

    # 5. Sayfayı yenile ve yeni sıranın veritabanında korunduğunu doğrula
    page.reload()
    page.wait_for_selector(".fav-row")
    assert page.locator(".fav-row .fav-title").nth(0).inner_text() == second_title

    # 6. Çıkış yap -> favorites.html artık erişilemez olmalı
    page.click("button.link-btn:has-text('Çıkış')")
    page.wait_for_url("**/index.html")
    page.goto(f"{live_server_url}/favorites.html")
    page.wait_for_url("**/login.html")


def test_xss_payload_in_search_does_not_execute(page, live_server_url: str):
    page.goto(f"{live_server_url}/index.html")
    page.wait_for_selector("#search-input")

    payload = "<img src=x onerror='window.__xssTriggered=true'>"
    page.fill("#search-input", payload)
    page.click("#search-form button[type='submit']")
    page.wait_for_selector("#empty-state:not([hidden])")

    assert page.evaluate("Boolean(window.__xssTriggered)") is False
    assert payload in page.locator("#results-heading").inner_text()


@pytest.mark.parametrize(
    ("width", "height"),
    [
        (1280, 800),  # Masaüstü
        (768, 1024),  # Tablet
        (390, 844),   # Mobil
    ],
)
def test_responsive_layout_no_horizontal_overflow(browser, live_server_url: str, width: int, height: int):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    pg = ctx.new_page()
    try:
        pg.goto(f"{live_server_url}/index.html")
        pg.wait_for_selector("#product-grid .item")
        has_overflow = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert has_overflow is False, f"{width}x{height} boyutunda yatay taşma oluştu"
    finally:
        ctx.close()
