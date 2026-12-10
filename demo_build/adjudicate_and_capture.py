import os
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
    page.on("console", lambda msg: print("CONSOLE:", msg.type, msg.text) if msg.type in ("error", "warning") else None)
    page.goto(URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_selector("text=case-mxgh57jw", timeout=30000)
    wait_stable(page)

    page.locator("text=case-mxgh57jw").first.click()
    page.wait_for_selector("button:has-text('adjudicate')", timeout=30000)
    wait_stable(page)

    adj_btn = page.locator("button:has-text('adjudicate')").first
    print("Clicking:", adj_btn.inner_text())
    adj_btn.click()

    # Poll every 10s up to 10 minutes
    for i in range(60):
        time.sleep(10)
        txt = page.inner_text("body")
        if "FINAL RULING" in txt:
            print(f"FINAL RULING appeared at {(i+1)*10}s!")
            break
        if i % 6 == 0:
            print(f"Still waiting at {(i+1)*10}s...")

    wait_stable(page)
    time.sleep(2.0)
    page.screenshot(path=os.path.join(OUT_DIR, "06_refund_ruling.png"))
    print("Saved 06_refund_ruling.png")
    print("=== REFUND RULING TEXT ===")
    print(page.inner_text("body"))

    page.locator("text=Back to Docket").first.click()
    page.wait_for_selector("text=case-mxggdcym", timeout=30000)
    page.wait_for_selector("text=case-mxgh57jw", timeout=30000)
    wait_stable(page)
    page.screenshot(path=os.path.join(OUT_DIR, "01_docket.png"))
    print("Saved 01_docket.png")

    browser.close()
