import os
import re
import time
from playwright.sync_api import sync_playwright

URL = "https://frontend-1x81.vercel.app"
OUT_DIR = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\shots"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.evaluate("() => document.fonts.ready")
    time.sleep(2.0)

    # Click #case-mxggdcym
    page.locator("text=case-mxggdcym").first.click()
    time.sleep(2.5)
    body_text = page.inner_text("body")
    print("=== RELEASE CASE TEXT ===")
    print(body_text)
    hashes = re.findall(r"0x[a-fA-F0-9]{64}", body_text)
    print("FOUND 64-HEX HASHES:", hashes)
    page.screenshot(path=os.path.join(OUT_DIR, "05_release_ruling.png"))

    # Click New Filing
    page.locator("text=New Filing").first.click()
    time.sleep(1.5)
    print("=== NEW FILING TEXT ===")
    print(page.inner_text("body")[:2000])
    browser.close()
