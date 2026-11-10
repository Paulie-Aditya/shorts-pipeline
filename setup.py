#!/usr/bin/env python3
"""One-time setup: downloads the free Kokoro TTS model and fonts.

    pip install -r requirements.txt
    python setup.py

Needs ffmpeg on your PATH (macOS: brew install ffmpeg, Windows: winget install ffmpeg,
Ubuntu: sudo apt install ffmpeg).
"""
import shutil
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "assets/models/kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "assets/models/voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
    "assets/fonts/Montserrat-Bold.ttf": "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Bold.ttf",
    "assets/fonts/Montserrat-ExtraBold.ttf": "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-ExtraBold.ttf",
    "assets/fonts/Montserrat-Black.ttf": "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Black.ttf",
}


def fetch(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length", 0))
        done = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {dest.name}: {done * 100 // total}%", end="", flush=True)
    tmp.rename(dest)
    print()


def main():
    for rel, url in FILES.items():
        dest = ROOT / rel
        if dest.exists() and dest.stat().st_size > 0:
            print(f"ok  {rel}")
            continue
        print(f"get {rel}")
        fetch(url, dest)
    if not shutil.which("ffmpeg"):
        print("\n!! ffmpeg not found. Install it and make sure it's on your PATH.")
        sys.exit(1)
    print("\nSetup complete. Try:  python make_video.py stories/shorts/01_lie_head.json --preview")


if __name__ == "__main__":
    main()
