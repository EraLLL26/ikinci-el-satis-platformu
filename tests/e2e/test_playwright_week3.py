"""Hafta 3 Playwright (Chromium) E2E Testleri — Sepet/Ödeme, Admin Paneli, 403 Yetki ve Mobil Uyum."""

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


def _login(page, base_url: str, email: str, password: str) -> None:
    page.goto(f"{base_url}/login.html")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("#submit-btn")
    page.wait_for_url("**/index.html")


def test_guest_redirected_from_cart_and_admin(page, live_server_url: str):
    page.goto(f"{live_server_url}/cart.html")
    page.wait_for_url("**/login.html")

    page.goto(f"{live_server_url}/admin.html")
    page.wait_for_url("**/login.html")


def test_user_cart_to_simulated_checkout_and_403_admin(page, live_server_url: str):
    _login(page, live_server_url, "demo@ikinciel.test", "Test1234")
    page.wait_for_selector("#product-grid .item-cart-btn")

    # İlk ilanı ana sayfadan sepete ekle
    first_title = page.locator("#product-grid .item-title").first.inner_text()
    page.locator("#product-grid .item-cart-btn").first.click()
    expect(page.locator("#product-grid .item-cart-btn").first).to_contain_text("Sepette")

    # Sepet sayfasına git
    page.click("a.btn-fav-nav:has-text('Sepet')")
    page.wait_for_url("**/cart.html")
    expect(page.locator("#cart-list .fav-title").first).to_have_text(first_title)

    # 1. Geçersiz kart numarası (BVA) -> hata mesajı görünmeli
    page.fill("#cardHolder", "Muhammed İkbal")
    page.fill("#cardNumber", "1234")
    page.fill("#expiry", "12/28")
    page.fill("#cvv", "123")
    page.fill("#shippingAddress", "Çankaya Mah. No:10 Ankara")
    page.click("#checkout-btn")
    expect(page.locator(".error[data-for='cardNumber']")).to_contain_text("16 haneli")

    # 2. Başarısız ödeme simülasyonu -> reddedilmeli ve sepet boşalmamalı
    page.fill("#cardNumber", "4543 6000 1234 5678")
    page.select_option("#simulateResult", "fail")
    page.click("#checkout-btn")
    expect(page.locator("#checkout-alert.alert-error")).to_be_visible()
    assert page.locator("#cart-list .fav-row").count() == 1

    # 3. Başarılı ödeme simülasyonu -> sipariş oluşmalı ve sepet boşalmalı
    page.select_option("#simulateResult", "success")
    page.click("#checkout-btn")
    expect(page.locator("#checkout-alert.alert-success")).to_be_visible()
    expect(page.locator("#cart-empty")).to_be_visible()
    expect(page.locator("#orders-list .order-card").first).to_contain_text(first_title)

    # 4. Normal kullanıcı admin.html'e girerse 403 ekranı görmeli
    page.goto(f"{live_server_url}/admin.html")
    expect(page.locator("#admin-forbidden")).to_be_visible()
    expect(page.locator("#admin-shell")).to_be_hidden()


def test_admin_panel_tabs_banned_words_ban_and_mobile_layout(browser, live_server_url: str):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    try:
        _login(pg, live_server_url, "admin@ikinciel.test", "Admin1234")
        expect(pg.locator("a.btn-admin-nav")).to_be_visible()

        pg.click("a.btn-admin-nav")
        pg.wait_for_url("**/admin.html")
        expect(pg.locator("#admin-shell")).to_be_visible()
        expect(pg.locator("#kpi-grid .kpi-card")).to_have_count(5)
        assert pg.locator("#users-tbody tr").count() >= 5

        # Kategori satış raporu sekmesi
        pg.click(".admin-tab[data-tab='sales']")
        expect(pg.locator("#pane-sales")).to_be_visible()
        expect(pg.locator("#sales-total-pill")).to_contain_text("satış")

        # Sohbet & Yasaklı Kelimeler sekmesi -> yeni kelime ekle + tara + ihlal edeni engelle
        pg.click(".admin-tab[data-tab='chats']")
        expect(pg.locator("#pane-chats")).to_be_visible()
        pg.fill("#new-banned-word", "bahis")
        pg.click("#banned-word-form button[type='submit']")
        expect(pg.locator("#banned-words-list")).to_contain_text("bahis")

        pg.click("#scan-chats-btn")
        expect(pg.locator("#admin-alert.alert-success")).to_be_visible()

        ban_btn = pg.locator("#conversations-list button:has-text('İhlal Edeni Engelle')").first
        expect(ban_btn).to_be_visible()
        ban_btn.click()
        expect(pg.locator("#conversations-list .status-err:has-text('Engellendi')").first).to_be_visible()

        # Şikayetler sekmesi -> ilk şikayeti İncelendi yap
        pg.click(".admin-tab[data-tab='complaints']")
        expect(pg.locator("#pane-complaints")).to_be_visible()
        pg.locator("#complaints-tbody button:has-text('İncelendi')").first.click()
        expect(pg.locator("#complaints-tbody .status-ok:has-text('İncelendi')").first).to_be_visible()

        # Popüler ürünler sekmesi
        pg.click(".admin-tab[data-tab='popular']")
        expect(pg.locator("#pane-popular")).to_be_visible()
        assert pg.locator("#popular-tbody tr").count() >= 10

        # Mobil görünümde (390x844) admin.html ve cart.html yatay taşma kontrolü
        pg.set_viewport_size({"width": 390, "height": 844})
        assert pg.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False

        pg.goto(f"{live_server_url}/cart.html")
        expect(pg.locator("#checkout-form")).to_be_visible()
        assert pg.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False
    finally:
        ctx.close()
