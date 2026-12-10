import json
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
    wait_stable(page)

    # 1. Click New Filing
    page.locator("text=New Filing").first.click()
    wait_stable(page)

    # Fill form if needed
    # Check inputs
    inputs = page.locator("input, textarea")
    count = inputs.count()
    print(f"Found {count} form fields")
    for i in range(count):
        el = inputs.nth(i)
        name = el.get_attribute("name") or el.get_attribute("placeholder") or f"field_{i}"
        val = el.input_value()
        print(f"  [{i}] {name}: {val[:60]}")

    # Capture 02_agreement_form.png
    page.screenshot(path=os.path.join(OUT_DIR, "02_agreement_form.png"))
    print("Saved 02_agreement_form.png")

    # Click File Agreement On-Chain
    page.locator("button:has-text('File Agreement On-Chain')").click()
    print("Clicked File Agreement On-Chain, waiting for confirmation...")

    # Wait for navigation or delivery section to appear (up to 180s)
    page.wait_for_selector("text=Submit Delivery, text=Delivery, text=Commit Delivery", timeout=180000)
    wait_stable(page)
    print("Agreement created! Current text:")
    print(page.inner_text("body")[:1500])

    browser.close()
