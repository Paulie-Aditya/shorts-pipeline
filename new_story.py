#!/usr/bin/env python3
"""Write a new story file with Claude (optional; needs ANTHROPIC_API_KEY).

  python new_story.py shorts "a town where your shadow does your chores"
  python new_story.py shorts --pitch 3          # Claude pitches 3 ideas, you pick
  python new_story.py horror "If your phone ever shows a call from your own number"
  python new_story.py history "The Dancing Plague of 1518"

Without an API key you can do the same thing in Claude Code or claude.ai: paste
STORY_FORMAT.md plus one example story and ask for a new one.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")


def example_for(style):
    folder = ROOT / "stories" / style
    files = sorted(f for f in folder.glob("*.json") if not f.name.startswith(("_", "00_")))
    return files[0].read_text() if files else ""


def next_id(style, slug):
    folder = ROOT / "stories" / style
    nums = [int(m.group(1)) for f in folder.glob("*.json") if (m := re.match(r"(\d+)_", f.name))]
    n = max(nums, default=0) + 1
    return f"{n:02d}_{slug}"


def ask(client, prompt, max_tokens=16000):
    msg = client.messages.create(model=MODEL, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}])
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("style", choices=["shorts", "horror", "history"])
    ap.add_argument("idea", nargs="?", default="")
    ap.add_argument("--pitch", type=int, default=0, help="pitch N ideas first")
    a = ap.parse_args()
    try:
        import anthropic
    except ImportError:
        sys.exit("pip install anthropic")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Set ANTHROPIC_API_KEY (or write the story in Claude Code using STORY_FORMAT.md).")
    client = anthropic.Anthropic()
    fmt = (ROOT / "STORY_FORMAT.md").read_text()
    cast = ""
    cast_file = ROOT / "stories" / a.style / "_cast.json"
    if cast_file.exists():
        cast = f"\nRecurring cast already defined (use these ids, don't redefine them):\n{cast_file.read_text()}\n"
    existing = [f.stem for f in (ROOT / "stories" / a.style).glob("*.json")]
    idea = a.idea
    if a.pitch or not idea:
        n = a.pitch or 3
        pitches = ask(client, f"{fmt}\n\nPitch {n} brand-new, original ideas for the '{a.style}' channel. "
                              f"Existing episodes (don't repeat): {existing}. One line each with the twist. Numbered list only.", 1500)
        print(pitches)
        idea = input("\nPick a number or type your own idea: ").strip()
        if idea.isdigit():
            for line in pitches.splitlines():
                if line.strip().startswith(f"{idea}."):
                    idea = line.split(".", 1)[1].strip()
    prompt = (f"{fmt}\n{cast}\nHere is an example story file in this style:\n{example_for(a.style)}\n\n"
              f"Write a NEW story file for the '{a.style}' style about: {idea}\n"
              f"Existing episodes (don't repeat): {existing}\n"
              "Use only scenes, props, expressions, acts and sfx listed above. "
              + ("For history, every fact must be true and verifiable; prefer well-documented events. " if a.style == "history" else "")
              + "Return ONLY the JSON, no commentary.")
    text = ask(client, prompt)
    m = re.search(r"\{.*\}", text, re.S)
    data = json.loads(m.group(0))
    slug = re.sub(r"[^a-z0-9]+", "_", (data.get("id") or idea).lower()).strip("_")[:30]
    data["id"] = next_id(a.style, re.sub(r"^\d+_", "", slug))
    data["style"] = a.style
    out = ROOT / "stories" / a.style / f"{data['id']}.json"
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print(f"\nwrote {out}\nnext: python make_video.py {out.relative_to(ROOT)} --stills   (check)  then without --stills")


if __name__ == "__main__":
    main()
