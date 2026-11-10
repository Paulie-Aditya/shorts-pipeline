#!/usr/bin/env python3
"""Stitch rendered vertical shorts into one long 16:9 compilation (better ad revenue
than Shorts alone). Each short sits centred on a blurred copy of itself.

  python compile.py out/shorts/*.mp4 -o out/compilation_01.mp4
"""
import argparse
import subprocess
import tempfile
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("-o", "--out", default="out/compilation.mp4")
    a = ap.parse_args()
    vids = [v for v in a.videos if not Path(v).name.startswith(("00_", "."))]
    tmpdir = Path(tempfile.mkdtemp())
    parts = []
    for i, v in enumerate(vids):
        p = tmpdir / f"{i:03d}.mp4"
        vf = ("[0:v]split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=30:5,eq=brightness=-0.15[bg];"
              "[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30,format=yuv420p")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-filter_complex", vf, "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(p)], check=True)
        parts.append(p)
        print(f"  {i + 1}/{len(vids)} {Path(v).name}")
    lst = tmpdir / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", a.out], check=True)
    print(f"-> {a.out}")


if __name__ == "__main__":
    main()
