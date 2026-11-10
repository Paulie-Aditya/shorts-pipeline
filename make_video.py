#!/usr/bin/env python3
"""Render story files into finished videos.

  python make_video.py stories/shorts/01_lie_head.json        # one video
  python make_video.py stories/shorts                          # every story in a folder
  python make_video.py stories/horror/ep01.json --stills       # one still per line (fast check)
  python make_video.py stories/shorts/01_lie_head.json --preview   # half-res quick render
  python make_video.py stories/shorts --jobs 2                 # render 2 videos in parallel

The style comes from the story's "style" field (shorts | horror | history) or
from the folder name.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def style_for(path):
    from styles import get_style
    data = json.loads(Path(path).read_text())
    name = data.get("style") or Path(path).parent.name
    return get_style(name)


def render_one(path, preview=False, stills=False, max_seconds=None, out=None):
    from core.engine import render_story
    st = style_for(path)
    return str(render_story(path, st, out_dir=out, preview=preview, stills=stills, max_seconds=max_seconds))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="story .json files or folders")
    ap.add_argument("--preview", action="store_true", help="half resolution")
    ap.add_argument("--stills", action="store_true", help="only write one PNG per line")
    ap.add_argument("--seconds", type=float, default=None, help="render only the first N seconds")
    ap.add_argument("--jobs", type=int, default=1, help="videos to render in parallel")
    ap.add_argument("--out", default=None, help="output folder (default out/<style>)")
    ap.add_argument("--skip-existing", action="store_true")
    a = ap.parse_args()
    files = []
    for p in a.paths:
        p = Path(p)
        files += sorted(f for f in p.glob("*.json") if not f.name.startswith(("_", "00_"))) if p.is_dir() else [p]
    if a.skip_existing:
        from styles import get_style
        keep = []
        for f in files:
            st = style_for(f)
            sid = json.loads(f.read_text()).get("id", f.stem)
            o = Path(a.out) if a.out else ROOT / "out" / st.name
            if not (o / f"{sid}.mp4").exists():
                keep.append(f)
        files = keep
    if not files:
        print("nothing to render")
        return
    if a.jobs > 1 and len(files) > 1:
        with ProcessPoolExecutor(a.jobs) as ex:
            futs = [ex.submit(render_one, str(f), a.preview, a.stills, a.seconds, a.out) for f in files]
            for path, f in zip(files, futs):
                try:
                    print(f.result())
                except Exception as e:  # keep going; report at the end
                    print(f"FAILED {path}: {e!r}")
    else:
        for f in files:
            try:
                print(render_one(str(f), a.preview, a.stills, a.seconds, a.out))
            except Exception as e:
                print(f"FAILED {f}: {e!r}")


if __name__ == "__main__":
    main()
