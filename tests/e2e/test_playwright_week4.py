"""Hafta 4 Playwright (Chromium) E2E Testleri — Teklif, Sohbet, Satıcı Profili, Puanlama, Raporlama."""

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


def test_guest_redirected_from_offers_and_chat(page, live_server_url: str):
    page.goto(f"{live_server_url}/offers.html")
    page.wait_for_url("**/login.html")

    page.goto(f"{live_server_url}/chat.html")
    page.wait_for_url("**/login.html")


def test_offer_chat_seller_review_report_and_mobile_e2e(page, live_server_url: str):
    # 1. Alıcı (demo@ikinciel.test) giriş yapsın
    _login(page, live_server_url, "demo@ikinciel.test", "Test1234")
    page.wait_for_selector("#product-grid .item")

    # İlk ilanın detay modalını aç ve fiyat teklifi gönder
    page.locator("#product-grid .item").first.click()
    expect(page.locator("#listing-modal")).to_be_visible()
    page.fill("#modal-offer-price", "10500")
    page.click("#modal-offer-btn")
    expect(page.locator("#toast")).to_contain_text("iletildi")

    # İlanı şikayet et (modal içinden)
    page.click("#modal-report-toggle")
    page.fill("#modal-report-reason", "Ürün açıklamasında batarya bilgisi eksik görünüyor.")
    page.click("#modal-report-submit")
    expect(page.locator("#toast")).to_contain_text("Bildiriminiz")

    # Satıcıya mesaj at -> chat.html'e yönlenmeli ve XSS metni güvenle basılmalı
    page.click("#modal-chat-btn")
    page.wait_for_url("**/chat.html**")
    expect(page.locator("#chat-shell")).to_be_visible()
    xss_msg = "Merhaba son fiyat nedir? <img src=x onerror='window.__chatXss=1'>"
    page.fill("#chat-input", xss_msg)
    page.click("#chat-send-btn")
    expect(page.locator("#chat-messages .chat-bubble").last).to_contain_text(xss_msg)
    assert page.evaluate("Boolean(window.__chatXss)") is False

    # Satıcı profili (satici1 -> user id 1) -> Paylaş, Puanla ve Satıcıyı Bildir
    page.goto(f"{live_server_url}/seller.html?id=1")
    expect(page.locator("#seller-shell")).to_be_visible()
    page.click("#share-profile-btn")
    expect(page.locator("#share-status")).to_contain_text("seller.html?id=1")

    expect(page.locator("#review-card")).to_be_visible()
    page.select_option("#review-rating", "5")
    page.fill("#review-comment", "Çok ilgili satıcı, teşekkürler.")
    page.click("#review-submit-btn")
    expect(page.locator("#seller-alert.alert-success")).to_be_visible()
    expect(page.locator("#seller-rating-pill")).to_contain_text("5.0 / 5")

    # Satıcıyı da profil üzerinden bildir
    page.click("#report-seller-toggle")
    page.fill("#report-seller-reason", "Satıcı profilinde yanıt süresi çok geç görünüyor.")
    page.click("#report-seller-submit")
    expect(page.locator("#report-seller-alert.alert-success")).to_be_visible()

    # Mobil görünümde (390x844) seller.html, chat.html, offers.html taşma kontrolü
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False
    page.goto(f"{live_server_url}/chat.html")
    expect(page.locator("#chat-shell")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False
    page.goto(f"{live_server_url}/offers.html")
    expect(page.locator("#pane-received")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth > window.innerWidth") is False

    # 2. Satıcı (satici1@ikinciel.test) giriş yapıp gelen teklifi kabul etsin
    page.set_viewport_size({"width": 1280, "height": 800})
    page.click("button.link-btn:has-text('Çıkış')")
    page.wait_for_url("**/index.html")
    _login(page, live_server_url, "satici1@ikinciel.test", "Satici1234")
    page.goto(f"{live_server_url}/offers.html")
    page.wait_for_selector("#received-list .fav-row")
    page.locator("#received-list .fav-row button:has-text('Kabul Et')").first.click()
    expect(page.locator("#offers-alert.alert-success")).to_be_visible()
    expect(page.locator("#received-list .status-ok:has-text('Kabul Edildi')").first).to_be_visible()
