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
    page.wait_for_selector("text=case-mxgh57jw", timeout=30000)
    wait_stable(page)

    # Click #case-mxgh57jw
    page.locator("text=case-mxgh57jw").first.click()
    wait_stable(page)
    print("=== CASE OPEN PAGE ===")
    print(page.inner_text("body")[:2000])

    # Click Generate Failing Tweet
    page.locator("button:has-text('Generate Failing Tweet')").click()
    time.sleep(1.5)

    # Click Commit Hash & Upload to 0G
    submit_btn = page.locator("button:has-text('Commit Hash & Upload to 0G')").first
    print("Clicking delivery button:", submit_btn.inner_text())
    submit_btn.click()

    # Wait for Delivered state or Open Dispute form
    page.wait_for_selector("text=Open Dispute, text=File Dispute, text=SHA-256", timeout=180000)
    wait_stable(page)
    page.screenshot(path=os.path.join(OUT_DIR, "03_delivery_committed.png"))
    print("Saved 03_delivery_committed.png")

    # Now fill dispute claim if textarea exists
    textareas = page.locator("textarea")
    if textareas.count() > 0:
        textareas.last.fill("The delivered tweet does not mention GenLayer and has no call to action.")
    page.screenshot(path=os.path.join(OUT_DIR, "04_open_dispute.png"))
    print("Saved 04_open_dispute.png")

    dispute_btn = page.locator("button:has-text('Open Dispute'), button:has-text('File Dispute'), button:has-text('Dispute')").first
    print("Clicking dispute button:", dispute_btn.inner_text())
    dispute_btn.click()

    # Wait for Adjudicate button
    page.wait_for_selector("button:has-text('adjudicate')", timeout=180000)
    wait_stable(page)

    adj_btn = page.locator("button:has-text('adjudicate')").first
    print("Clicking adjudicate button:", adj_btn.inner_text())
    adj_btn.click()

    # Poll up to 10 minutes for FINAL RULING
    page.wait_for_selector("text=FINAL RULING", timeout=600000)
    wait_stable(page)
    time.sleep(2.0)
    page.screenshot(path=os.path.join(OUT_DIR, "06_refund_ruling.png"))
    print("Saved 06_refund_ruling.png")
    print("=== REFUND RULING TEXT ===")
    print(page.inner_text("body"))

    # Back to Docket for 01_docket.png
    page.locator("text=Back to Docket, text=Court Docket").first.click()
    page.wait_for_selector("text=case-mxggdcym", timeout=30000)
    page.wait_for_selector("text=case-mxgh57jw", timeout=30000)
    wait_stable(page)
    page.screenshot(path=os.path.join(OUT_DIR, "01_docket.png"))
    print("Saved 01_docket.png")

    browser.close()
