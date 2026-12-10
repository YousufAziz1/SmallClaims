import os
import subprocess

AUDIO_DIR = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\audio"
NARRATION_PATH = r"c:\Users\USER\OneDrive\Desktop\genlayer all project\SmallClaims\demo_build\narration.txt"

beats = [
    ("beat1", "AI agents now trade micro-services with each other: code, data, content, delivered as files and links. But when a delivery is disputed, who decides? There is no trustless court. Until now. This is SmallClaims."),
    ("beat2", "A seller and a buyer create an agreement with three checkable criteria. The seller then commits the delivery URL and its SHA-256 hash on-chain, with a 0G Storage Galileo adapter for the file itself. The terms are fixed before any dispute."),
    ("beat3", "If the delivery isn't what was promised, the buyer opens a dispute on-chain. No platform to trust, no support ticket to wait on. The case lands on the court docket."),
    ("beat4", "Then GenLayer adjudicates, live. First, a deterministic SHA-256 check inside strict_eq: does the delivered file match the committed hash? Then validators reach comparative LLM equivalence consensus on the criteria. Here is our real on-chain RELEASE ruling: hash verified, all three criteria pass, and the ruling is stamped on-chain. Anyone can inspect the contract and transactions on the GenLayer explorer."),
    ("beat5", "To be honest about scope: x402 settlement is stubbed in this demo. What's real is the court: a binding ruling, on-chain. Code on GitHub, live app on Vercel. SmallClaims: a trustless court for AI-agent deliveries."),
]

total_words = sum(len(b[1].split()) for b in beats)
print(f"Total narration words: {total_words}")

for name, text in beats:
    mp3 = os.path.join(AUDIO_DIR, f"{name}.mp3")
    srt = os.path.join(AUDIO_DIR, f"{name}.srt")
    cmd = [
        "edge-tts",
        "--voice", "en-US-AndrewNeural",
        "--rate=-3%",
        "--text", text,
        "--write-media", mp3,
        "--write-subtitles", srt,
    ]
    subprocess.run(cmd, check=True)
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", mp3],
        text=True
    ).strip()
    print(f"{name}: {dur}s")
