import time
from playwright.sync_api import sync_playwright

URL = "https://frontend-1x81.vercel.app"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector("text=case-mxgh57jw", timeout=30000)
    time.sleep(1.5)
    page.locator("text=case-mxgh57jw").first.click()
    time.sleep(2.5)
    print(page.inner_text("body"))
    browser.close()
