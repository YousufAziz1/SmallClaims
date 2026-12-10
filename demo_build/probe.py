import json
import os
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
    time.sleep(2.5)
    text = page.inner_text("body")
    print("BODY TEXT LENGTH:", len(text))
    print("--- BODY PREVIEW ---")
    print(text[:2500])
    page.screenshot(path=os.path.join(OUT_DIR, "00_probe_docket.png"))
    browser.close()
