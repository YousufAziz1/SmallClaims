import json
import os
import re
import subprocess
from playwright.sync_api import sync_playwright

REPO = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims"
AUDIO_DIR = os.path.join(REPO, "demo_build", "audio")
CARDS_DIR = os.path.join(REPO, "demo_build", "cards")
SRT_OUT = os.path.join(REPO, "smallclaims_demo_90s.srt")

# 1. Measure beats and build mastered voiceover.mp3 + smallclaims_demo_90s.srt
beats = ["beat1", "beat2", "beat3", "beat4", "beat5"]
durs = []
for b in beats:
    mp3 = os.path.join(AUDIO_DIR, f"{b}.mp3")
    d = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp3],
        text=True
    ).strip())
    durs.append(d)

# Generate 0.25s silence and 1.0s lead-in silence
sil_025 = os.path.join(AUDIO_DIR, "sil_025.mp3")
sil_100 = os.path.join(AUDIO_DIR, "sil_100.mp3")
subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.25", "-c:a", "libmp3lame", "-b:a", "192k", sil_025], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "1.0", "-c:a", "libmp3lame", "-b:a", "192k", sil_100], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

concat_list = os.path.join(AUDIO_DIR, "concat.txt")
with open(concat_list, "w", encoding="utf-8") as f:
    f.write(f"file '{sil_100}'\n")
    for i, b in enumerate(beats):
        f.write(f"file '{os.path.join(AUDIO_DIR, b + '.mp3')}'\n")
        if i < len(beats) - 1:
            f.write(f"file '{sil_025}'\n")

raw_vo = os.path.join(AUDIO_DIR, "voiceover_raw.mp3")
master_vo = os.path.join(AUDIO_DIR, "voiceover.mp3")
subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", raw_vo], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Master with loudnorm I=-16 TP=-1.5 LRA=11 and 20ms fades
total_raw = 1.0 + sum(durs) + 0.25 * (len(beats) - 1)
fade_out_start = max(0.0, total_raw - 0.02)
subprocess.run([
    "ffmpeg", "-y", "-i", raw_vo,
    "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.02,afade=t=out:st={fade_out_start:.3f}:d=0.02",
    "-ar", "48000", "-b:a", "192k", master_vo
], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# Build combined SRT
def parse_ts(ts):
    h, m, s_ms = ts.split(":")
    s, ms = s_ms.split(",")
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000.0

def fmt_ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

offset = 1.0
srt_entries = []
idx = 1
for i, b in enumerate(beats):
    srt_path = os.path.join(AUDIO_DIR, f"{b}.srt")
    with open(srt_path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    blocks = re.split(r"\n\s*\n", content)
    for blk in blocks:
        lines = blk.strip().splitlines()
        if len(lines) >= 3 and "-->" in lines[1]:
            t1, t2 = [x.strip() for x in lines[1].split("-->")]
            start = parse_ts(t1) + offset
            end = parse_ts(t2) + offset
            text = " ".join(lines[2:])
            srt_entries.append(f"{idx}\n{fmt_ts(start)} --> {fmt_ts(end)}\n{text}\n")
            idx += 1
    offset += durs[i] + 0.25

with open(SRT_OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(srt_entries))
print("Wrote", SRT_OUT)

# 2. Render Paper-and-Ink Cards & Lower-Thirds via Playwright
COMMON_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400;600&family=Playfair+Display:wght@600;700&display=swap');
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  width: 1920px; height: 1080px;
  font-family: 'Inter', system-ui, sans-serif;
  color: #181613;
}
"""

def render_html(html_str, out_png, transparent=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        page.set_content(html_str)
        page.evaluate("() => document.fonts.ready")
        page.screenshot(path=out_png, omit_background=transparent)
        browser.close()

# Title card
render_html(f"""<!DOCTYPE html><html><head><style>{COMMON_CSS}
body {{ background: #FBF8F1; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; border: 24px solid #FBF8F1; }}
.frame {{ border: 2px solid #181613; padding: 90px 140px; max-width: 1400px; }}
.eyebrow {{ font-size: 26px; letter-spacing: 0.18em; text-transform: uppercase; color: #B42318; font-weight: 700; margin-bottom: 28px; }}
h1 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 112px; font-weight: 700; line-height: 1.05; margin-bottom: 28px; }}
.sub {{ font-size: 36px; color: #181613; opacity: 0.85; }}
</style></head><body>
<div class="frame">
  <div class="eyebrow">Internet Court · Partner Demo Lab</div>
  <h1>SmallClaims</h1>
  <div class="sub">A trustless court for AI-agent deliveries</div>
</div></body></html>""", os.path.join(CARDS_DIR, "title_card.png"))

# Explainer card
render_html(f"""<!DOCTYPE html><html><head><style>{COMMON_CSS}
body {{ background: #FBF8F1; display: flex; justify-content: center; align-items: center; }}
.box {{ border-left: 8px solid #B42318; padding: 60px 80px; max-width: 1500px; background: #FFFFFF; box-shadow: 0 12px 40px rgba(24,22,19,0.08); }}
.kicker {{ font-size: 24px; text-transform: uppercase; letter-spacing: 0.15em; color: #B42318; font-weight: 700; margin-bottom: 28px; }}
.step {{ font-family: 'Playfair Display', Georgia, serif; font-size: 52px; font-weight: 600; line-height: 1.35; }}
.arrow {{ color: #B42318; margin: 0 18px; }}
</style></head><body>
<div class="box">
  <div class="kicker">GenLayer Adjudication Pipeline</div>
  <div class="step">1 Deterministic SHA-256 check <span class="arrow">→</span> 2 Comparative LLM equivalence consensus</div>
</div></body></html>""", os.path.join(CARDS_DIR, "explainer_card.png"))

# Scope card
render_html(f"""<!DOCTYPE html><html><head><style>{COMMON_CSS}
body {{ background: #FBF8F1; display: flex; justify-content: center; align-items: center; }}
.box {{ border: 2px solid #181613; padding: 64px 96px; max-width: 1500px; background: #FFFFFF; }}
.kicker {{ font-size: 24px; text-transform: uppercase; letter-spacing: 0.15em; color: #B42318; font-weight: 700; margin-bottom: 24px; }}
.line {{ font-family: 'Playfair Display', Georgia, serif; font-size: 48px; font-weight: 600; }}
</style></head><body>
<div class="box">
  <div class="kicker">Honest Scope</div>
  <div class="line">x402 settlement: stubbed &nbsp;|&nbsp; Court ruling: binding, on-chain</div>
</div></body></html>""", os.path.join(CARDS_DIR, "scope_card.png"))

# Outro card
render_html(f"""<!DOCTYPE html><html><head><style>{COMMON_CSS}
body {{ background: #FBF8F1; display: flex; justify-content: center; align-items: center; }}
.card {{ border: 2px solid #181613; padding: 72px 100px; width: 1500px; background: #FFFFFF; position: relative; }}
h2 {{ font-family: 'Playfair Display', Georgia, serif; font-size: 64px; margin-bottom: 36px; }}
.row {{ font-size: 30px; margin-bottom: 18px; }}
.label {{ font-weight: 700; color: #B42318; display: inline-block; width: 220px; }}
.mono {{ font-family: 'JetBrains Mono', monospace; font-size: 27px; }}
.seal {{ position: absolute; right: 72px; top: 64px; width: 140px; height: 140px; border: 4px solid #B42318; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #B42318; font-family: 'Playfair Display', serif; font-size: 22px; font-weight: 700; transform: rotate(-12deg); opacity: 0.85; }}
</style></head><body>
<div class="card">
  <div class="seal">SMALLCLAIMS</div>
  <h2>SmallClaims</h2>
  <div class="row"><span class="label">GitHub</span><span class="mono">https://github.com/YousufAziz1/SmallClaims</span></div>
  <div class="row"><span class="label">Live App</span><span class="mono">https://frontend-1x81.vercel.app</span></div>
  <div class="row"><span class="label">Contract</span><span class="mono">0x68c67d8b31F7501ed1045797dFa17412FEc68076</span></div>
</div></body></html>""", os.path.join(CARDS_DIR, "outro_card.png"))

# Lower-thirds (transparent PNGs)
lower_thirds = [
    ("lt_1.png", "1 - Agreement + 3 criteria"),
    ("lt_2.png", "2 - Delivery + SHA-256"),
    ("lt_3.png", "3 - Dispute opened"),
    ("lt_4.png", "4 - GenLayer consensus"),
    ("lt_5.png", "5 - RELEASE ruling"),
    ("lt_6.png", "6 - Explorer proof"),
]
for fname, label in lower_thirds:
    render_html(f"""<!DOCTYPE html><html><head><style>{COMMON_CSS}
body {{ background: transparent; display: flex; align-items: flex-end; justify-content: flex-start; padding: 0 0 48px 56px; }}
.strip {{ background: rgba(251, 248, 241, 0.96); border-left: 8px solid #B42318; padding: 16px 36px; box-shadow: 0 8px 24px rgba(24,22,19,0.14); }}
.txt {{ font-size: 46px; font-weight: 700; color: #181613; }}
</style></head><body>
<div class="strip"><div class="txt">{label}</div></div>
</body></html>""", os.path.join(CARDS_DIR, fname), transparent=True)

print("All cards and lower-thirds rendered!")
