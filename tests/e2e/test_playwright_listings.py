"""Playwright (Chromium) E2E Testleri — İlan Ekleme, Düzenleme, Silme ve Mobil Uyum."""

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


def test_guest_redirected_from_my_listings(page, live_server_url: str):
    page.goto(f"{live_server_url}/my-listings.html")
    page.wait_for_url("**/login.html")


def test_create_edit_delete_listing_and_mobile_layout(page, live_server_url: str):
    # 1. Giriş yap
    page.goto(f"{live_server_url}/login.html")
    page.fill("#email", "demo@ikinciel.test")
    page.fill("#password", "Test1234")
    page.click("#submit-btn")
    page.wait_for_url("**/index.html")

    # 2. '+ İlan Ver' üzerinden İlanlarım sayfasına git
    page.click("#sell-btn")
    page.wait_for_url("**/my-listings.html**")
    expect(page.locator("#listing-form")).to_be_visible()

    # 3. BVA: Kısa başlık hata mesajı göstermeli
    page.fill("#listing-title", "Kısa")
    page.select_option("#listing-category", "1")
    page.fill("#listing-price", "1200")
    page.fill("#listing-description", "En az on karakterlik açıklama.")
    page.click("#listing-submit-btn")
    expect(page.locator(".error[data-for='title']")).to_contain_text("5-100")

    # 4. Geçerli ilan oluştur (XSS metni düz metin olarak basılmalı)
    xss_title = "Kablosuz Kulaklık <script>window.__xss=1</script>"
    page.fill("#listing-title", xss_title)
    page.fill("#listing-price", "2400")
    page.fill("#listing-city", "Ankara")
    page.fill("#listing-description", "Temiz kullanılmış Bluetooth kulaklık, kutulu.")
    page.click("#listing-submit-btn")
    expect(page.locator("#listing-form-alert.alert-success")).to_be_visible()
    expect(page.locator("#my-listings-list .fav-title").first).to_have_text(xss_title)
    assert page.evaluate("Boolean(window.__xss)") is False

    # 5. Ana sayfada aramada görünmeli
    page.goto(f"{live_server_url}/index.html?q=Kablosuz")
    page.wait_for_selector("#product-grid .item")
    expect(page.locator("#product-grid .item-title").first).to_have_text(xss_title)

    # 6. İlanlarım sayfasında ilanı düzenle
    page.goto(f"{live_server_url}/my-listings.html")
    page.wait_for_selector("#my-listings-list .fav-row")
    page.locator("#my-listings-list .fav-row button:has-text('Düzenle')").first.click()
    page.fill("#listing-title", "Güncellenmiş Bluetooth Kulaklık")
    page.fill("#listing-price", "1950")
    page.click("#listing-submit-btn")
    expect(page.locator("#listing-form-alert.alert-success")).to_be_visible()
    expect(page.locator("#my-listings-list .fav-title").first).to_have_text("Güncellenmiş Bluetooth Kulaklık")

    # 7. Mobil görünümde (390x844) yatay taşma olmamalı
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False

    # 8. İlanı sil ve listeden kaybolduğunu doğrula
    page.locator("#my-listings-list .fav-row button:has-text('Sil')").first.click()
    expect(page.locator("#my-listings-empty")).to_be_visible()
