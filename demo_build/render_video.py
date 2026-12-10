import os
import subprocess

REPO = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims"
SHOTS = os.path.join(REPO, "demo_build", "shots")
CARDS = os.path.join(REPO, "demo_build", "cards")
SEGS = os.path.join(REPO, "demo_build", "segments")
VO = os.path.join(REPO, "demo_build", "audio", "voiceover.mp3")
OUT_MP4 = os.path.join(REPO, "smallclaims_demo_90s.mp4")

# (img_path, lt_path_or_None, duration_sec, zoom_dir)
# 8 xfades of 0.4s = 3.2s overlap. Total raw = 93.7s -> final = 90.5s
timeline = [
    (os.path.join(CARDS, "title_card.png"), None, 3.4, "none"),
    (os.path.join(SHOTS, "01_docket.png"), None, 13.8, "in"),
    (os.path.join(SHOTS, "02_agreement_form.png"), os.path.join(CARDS, "lt_1.png"), 8.8, "in"),
    (os.path.join(SHOTS, "03_delivery_committed.png"), os.path.join(CARDS, "lt_2.png"), 8.8, "in"),
    (os.path.join(SHOTS, "04_open_dispute.png"), os.path.join(CARDS, "lt_3.png"), 10.7, "in"),
    (os.path.join(CARDS, "explainer_card.png"), os.path.join(CARDS, "lt_4.png"), 7.4, "none"),
    (os.path.join(SHOTS, "05_release_ruling.png"), os.path.join(CARDS, "lt_5.png"), 11.7, "in"),
    (os.path.join(SHOTS, "07_explorer.png"), os.path.join(CARDS, "lt_6.png"), 10.4, "in"),
    (os.path.join(CARDS, "scope_card.png"), None, 8.4, "none"),
    (os.path.join(CARDS, "outro_card.png"), None, 10.7, "none"),
]

seg_files = []
for i, (img, lt, dur, zdir) in enumerate(timeline):
    seg = os.path.join(SEGS, f"seg_{i:02d}.mp4")
    frames = int(round(dur * 30))
    if zdir == "in":
        # Upscale to 3840x2160 then slow zoompan max 6%
        vf = f"scale=3840:2160,zoompan=z='min(zoom+0.0002,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps=30,format=yuv420p"
    else:
        vf = f"scale=1920:1080,fps=30,format=yuv420p"

    if lt:
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-t", str(dur), "-i", img,
            "-loop", "1", "-t", str(dur), "-i", lt,
            "-filter_complex", f"[0:v]{vf}[bg];[1:v]format=rgba,fade=t=in:st=0.2:d=0.3:alpha=1,fade=t=out:st={dur-0.5:.2f}:d=0.3:alpha=1[fg];[bg][fg]overlay=0:0:shortest=1,format=yuv420p[v]",
            "-map", "[v]", "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "16", seg
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-t", str(dur), "-i", img,
            "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "16", seg
        ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    seg_files.append((seg, dur))
    print(f"Rendered seg_{i:02d}.mp4 ({dur}s)")

# Build xfade filter_complex
inputs = []
for s, _ in seg_files:
    inputs.extend(["-i", s])
inputs.extend(["-i", VO])

fc_parts = []
cur_label = "[0:v]"
cur_offset = seg_files[0][1] - 0.4
for i in range(1, len(seg_files)):
    out_label = f"[v{i}]" if i < len(seg_files) - 1 else "[vout]"
    fc_parts.append(f"{cur_label}[{i}:v]xfade=transition=fade:duration=0.4:offset={cur_offset:.3f}{out_label}")
    cur_label = out_label
    cur_offset += seg_files[i][1] - 0.4

vo_idx = len(seg_files)
fc_parts.append(f"[{vo_idx}:a]apad[aout]")
fc = ";".join(fc_parts)

cmd = [
    "ffmpeg", "-y", *inputs,
    "-filter_complex", fc,
    "-map", "[vout]", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
    "-shortest", "-movflags", "+faststart", OUT_MP4
]
subprocess.run(cmd, check=True)
print("Rendered", OUT_MP4)
