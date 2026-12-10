import json
import os
from datetime import datetime, timezone
from PIL import Image, ImageStat

SHOTS_DIR = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\shots"
MANIFEST_PATH = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\manifest.json"

shots_meta = [
    {
        "file": "01_docket.png",
        "shows": "Court Docket showing live cases (#case-mxggdcym RULED RELEASE and #case-mxgh57jw)",
        "case_id": "case-mxggdcym, case-mxgh57jw",
        "tx_hash": "none visible on docket",
        "status": "RULED RELEASE / DISPUTED",
    },
    {
        "file": "02_agreement_form.png",
        "shows": "New Service Agreement form with 3 checkable acceptance criteria filled in before submit",
        "case_id": "new-filing",
        "tx_hash": "pre-submit",
        "status": "FORM_READY",
    },
    {
        "file": "03_delivery_committed.png",
        "shows": "Delivery committed on-chain for #case-mxgh57jw using failing-tweet.txt",
        "case_id": "case-mxgh57jw",
        "tx_hash": "not displayed on screen",
        "status": "DELIVERED",
    },
    {
        "file": "04_open_dispute.png",
        "shows": "Open Buyer Dispute screen with claim text filled in",
        "case_id": "case-mxgh57jw",
        "tx_hash": "pre-submit",
        "status": "OPEN_DISPUTE",
    },
    {
        "file": "05_release_ruling.png",
        "shows": "RELEASE panel for #case-mxggdcym: SHA-256 Verified, 3/3 criteria pass, FINAL RULING RELEASE",
        "case_id": "case-mxggdcym",
        "tx_hash": "0xac20195c... (truncated in UI)",
        "status": "RULED_RELEASE",
    },
    {
        "file": "07_explorer.png",
        "shows": "GenLayer Studio Explorer page",
        "case_id": "contract 0x68c67d8b31F7501ed1045797dFa17412FEc68076",
        "tx_hash": "none",
        "status": "EXPLORER_LIVE",
    },
]

now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
manifest = {"generated_utc": now_utc, "contract_address": "0x68c67d8b31F7501ed1045797dFa17412FEc68076", "captures": []}

for item in shots_meta:
    path = os.path.join(SHOTS_DIR, item["file"])
    img = Image.open(path).convert("L")
    stat = ImageStat.Stat(img)
    stddev = stat.stddev[0]
    hist = img.histogram()
    total = sum(hist)
    max_pct = max(sum(hist[max(0, i-4):min(256, i+5)]) for i in range(256)) / total * 100.0
    ok = (stddev >= 15.0) and (max_pct <= 97.0)
    print(f"{item['file']}: stddev={stddev:.2f}, max_band={max_pct:.2f}%, ok={ok}")
    item["utc_timestamp"] = now_utc
    item["pillow_stddev"] = round(stddev, 2)
    item["pillow_ok"] = ok
    manifest["captures"].append(item)

with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
print("Wrote", MANIFEST_PATH)
