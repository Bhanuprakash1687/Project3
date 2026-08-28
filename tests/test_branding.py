from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "http://localhost:8000/"


def html_pages():
    return sorted(
        path for path in ROOT.rglob("*.html")
        if "feed" not in path.parts
        and "wp-json" not in path.parts
        and 'logo-kryphos.png' in path.read_text(encoding="utf-8", errors="ignore")
    )


def relative_url(path):
    return urljoin(BASE_URL, path.relative_to(ROOT).as_posix())


def test_all_html_pages_have_visible_logos():
    pages = html_pages()
    failures = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        for path in pages:
            url = relative_url(path)
            response = page.goto(url, wait_until="domcontentloaded", timeout=10000)
            logo_state = page.locator('img[src*="logo-kryphos.png"]').evaluate_all(
                "images => images.map(image => ({complete: image.complete, width: image.naturalWidth}))"
            )
            if response is None or response.status != 200:
                failures.append(f"{path}: HTTP {response.status if response else 'no response'}")
            elif not logo_state or any(not image["complete"] or image["width"] == 0 for image in logo_state):
                failures.append(f"{path}: logo image is not loaded")
        browser.close()

    assert not failures, "\n".join(failures)


def test_services_logo_with_selenium():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,900")
    driver = webdriver.Chrome(options=options)
    try:
        driver.get(f"{BASE_URL}services/index.html?selenium-branding-test=1")
        images = driver.find_elements("css selector", 'img[src*="logo-kryphos.png"]')
        assert images, "Services page has no logo image"
        assert all(image.get_attribute("naturalWidth") not in (None, "0") for image in images)
    finally:
        driver.quit()
