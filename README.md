# Toon Factory: animated videos from a story file

Three faceless YouTube channels, one pipeline. You write (or ask Claude for) a story JSON;
`make_video.py` turns it into a finished, voiced, scored, captioned MP4. Everything runs
locally and free: Kokoro-82M for voices, procedurally generated music and sound effects,
and Skia for the animation. Nothing is downloaded per video and nothing is licensed.

| channel | style pack | format | example |
|---|---|---|---|
| **Blockton Stories**: "In this town..." comedy shorts | `shorts` (blocky toon town) | 1080x1920 Shorts, 35-55 s | `stories/shorts/01_lie_head.json` |
| **Rules After Dark**: rules horror | `horror` (white doodles on black) | 1920x1080, 8-12 min | `stories/horror/01_basement_voice.json` |
| **Wait, That Happened?**: true history & myths | `history` (flat explainer) | 1920x1080, 8-12 min | `stories/history/01_emu_war.json` |

## Setup (once)

```bash
pip install -r requirements.txt
python setup.py          # downloads the Kokoro voice model (~350 MB) and fonts
```
You also need **ffmpeg** on your PATH.

## Make videos

```bash
python make_video.py stories/shorts/01_lie_head.json            # one video -> out/shorts/
python make_video.py stories/shorts --jobs 4 --skip-existing     # every new story in a folder
python make_video.py stories/horror/01_basement_voice.json --stills   # one PNG per line, fast check
python make_video.py stories/history/01_emu_war.json --preview  # half-res draft
python compile.py out/shorts/*.mp4 -o out/compilation_01.mp4    # 16:9 long-form compilation of shorts
```

Each render writes `<id>.mp4`, `<id>.txt` (title, description and hashtags to paste into
YouTube), and for long-form a `<id>_thumb.png` thumbnail.

## New stories

- **In Claude Code**: "write shorts episode 11 about a town where ..." (CLAUDE.md tells it how).
- **With the API**: `python new_story.py shorts --pitch 3` or `python new_story.py history "The Dancing Plague of 1518"`.
- **By hand**: copy an existing story and follow [STORY_FORMAT.md](STORY_FORMAT.md).

## Layout

```
core/      engine (director + renderer), rig (characters, faces, poses), props, tts, audio
styles/    blocky.py (shorts), doodle.py (horror), flat.py (history): scenes + look + format
stories/   <style>/*.json  (shorts/_cast.json = recurring cast)
out/       rendered videos (git-ignored)
cache/     cached voice lines (git-ignored, safe to delete)
```

## Monetisation notes

- YouTube's July 2025 and July 2026 "inauthentic content" updates target template-made, near-identical
  AI videos. Keep every story genuinely different, add your own ideas, and don't bulk-upload.
  Recording your own voice (drop a WAV in, or swap the TTS) is the strongest signal of human input.
- Shorts pay roughly $0.03-0.07 per 1,000 views. The money is in long-form (8+ min unlocks mid-roll ads):
  use `compile.py` for the shorts channel, and keep horror and history episodes above 8 minutes.
- Mark the shorts channel **not made for kids**, and write for teens and adults; Made for Kids cuts ad revenue sharply.
- The shorts use an original blocky cast. Don't put Roblox's name, logo or avatars in videos, titles or thumbnails.
