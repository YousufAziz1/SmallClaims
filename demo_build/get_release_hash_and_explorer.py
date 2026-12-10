import os
import re
import time
from playwright.sync_api import sync_playwright

URL = "https://frontend-1x81.vercel.app"
OUT_DIR = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\shots"

def wait_stable(page):
    try:
        page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass
    page.evaluate("() => document.fonts.ready")
    time.sleep(1.5)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector("text=case-mxggdcym", timeout=30000)
    wait_stable(page)

    page.locator("text=case-mxggdcym").first.click()
    page.wait_for_selector("text=FINAL RULING", timeout=30000)
    wait_stable(page)

    # Check links and full text
    links = page.locator("a").all()
    for a in links:
        href = a.get_attribute("href") or ""
        if "0x" in href or "explorer" in href.lower() or "studio" in href.lower():
            print("LINK:", href)

    body_text = page.inner_text("body")
    hashes = re.findall(r"0x[a-fA-F0-9]{64}", body_text)
    print("RELEASE 64-HEX HASHES:", hashes)

    # Capture 07_explorer.png from GenLayer Studio
    page.goto("https://studio.genlayer.com", wait_until="domcontentloaded", timeout=30000)
    wait_stable(page)
    time.sleep(2.0)
    page.screenshot(path=os.path.join(OUT_DIR, "07_explorer.png"))
    print("Saved 07_explorer.png")

    browser.close()
