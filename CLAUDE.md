# Toon Factory: notes for Claude Code

This repo turns story JSON files into finished animated videos for three YouTube channels.
Read `STORY_FORMAT.md` before writing or editing any story; it lists every scene, prop,
expression, act and sound effect the engine supports. Don't invent names that aren't listed.

## Commands
- Setup (once per machine): `pip install -r requirements.txt && python setup.py` (needs ffmpeg)
- Check a story quickly: `python make_video.py stories/<style>/<file>.json --stills`, then look at
  `out/<style>/<id>_stills/*.png` (one frame per line, plus the thumbnail for long-form)
- Render: `python make_video.py stories/<style>/<file>.json` (or a folder, with `--jobs N --skip-existing`)
- Shorts compilation: `python compile.py out/shorts/*.mp4 -o out/compilation_NN.mp4`

## Making a new episode (the usual request)
1. Look at the existing files in `stories/<style>/` and don't repeat a premise.
2. Write `stories/<style>/NN_slug.json` (next number). Shorts reuse `stories/shorts/_cast.json`.
3. Run `--stills` and look at every PNG: faces above the caption band, nothing cropped,
   props readable, no overlapping text. Fix and re-check before the full render.
4. Render, then report the mp4 path and the `.txt` (title, description, tags).

## Channel rules
- **shorts / Blockton Stories**: "In this town, ..." premise in line 1, escalation, a "You see," explanation
  in the `dream` scene, then a twist that is shown on screen. 13-18 lines, 35-55 s. Original.
  Never use Roblox's name, logo or avatars; the cast is our own.
  Posted live to YouTube at 09:00/14:00/19:00 IST (`publish.yml`) and as Instagram reels at
  09:00/10:00/12:00/16:00/18:00/21:00 IST (`publish-instagram.yml`, `--slots`), both from the `videos` release.
  GitHub's cron is unreliable here (Instagram's never fired, others ran hours late), so `trigger_due.py`, run every
  15 min by a LaunchAgent on the Mac (`python3.11 trigger_due.py --install`, log ~/Library/Logs/toon-trigger.log),
  starts whichever workflow has a slot due; every workflow uses `--slots`, so extra or late starts are harmless.
  On GitHub, Instagram reels are created from a signed `video_url` to the release asset: rupload.facebook.com
  rejects uploads from GitHub's machines (ProcessingFailedError), though it works from the Mac.
  Instagram captions copy the hand-posted ones (they got ~35 likes; the long auto caption on 15 got 1): one line,
  the title without emoji, then `#roblox #story`. No description, comment prompt or tag pile.
  **From episode 61 on** (01-60 stay as they are): written for teens and adults, not kids. Drier humor, sharper or
  bittersweet twists (still no gore). Every episode has a `comment_prompt` (YouTube description only) and a `format` tag, and the formats are
  an ongoing test, compared with `python publish.py --ig-report`:
  `series` (3 parts with part numbers and a cliffhanger, "PART N NEXT" banner), `question` (ends by asking the
  viewer to pick a side), `edge` (standalone, adult/relatable humor). Make more of whichever format wins on follows
  and comments, not just views. 61-72 were the first test batch (2026-11-11).
- **horror / Rules After Dark**: "If your X ever does Y... DON'T Z". Rule cards, nights that test each rule,
  a late twist, ending on the title card. Aim for 1,300-1,800 words (8+ min) for mid-roll ads. No gore.
- **horror_shorts / Rules After Dark Shorts**: one rule, one test, a twist shown on screen, ending on the rule card again
  so it loops. 12-14 lines, 33-45 s. See the horror shorts rules in STORY_FORMAT.md. Posted by
  `.github/workflows/publish-horror.yml` (`python publish.py --channel horror`, videos on the `horror-videos` release),
  5 a day, each live at its own slot: 09:30/11:00/13:00/17:00/18:00 IST (the user's active windows 9-11, 12-2, 5-6).
  First numbers (11 Nov, ~1h after posting): 04 fifth door 204 views, 01 fourteen stairs 147, the rest under 5.
  Both winners hook on a familiar count in your own house being off by one; 11-30 use that hook for about half.
- **history / Wait, That Happened?**: true stories and myths only. Web-search and verify every name, date
  and number; when sources disagree, say so in the script. 1,300-1,800 words, chapters via `card`.
- Vary every episode (premise, scenes, structure) because YouTube demonetises near-identical
  template videos. The user occasionally sends their own story ideas; use them.

## Code map
- `core/engine.py`: Story (timeline, state carried line to line, camera) and Renderer (frames, transitions, captions)
- `core/rig.py`: character skeleton, poses (`pose_for`), expressions (`EXPR`), person/creature/dog/bird drawing
- `core/props.py`: props (`prop_<name>` functions, registered automatically)
- `core/audio.py`: procedural SFX (`SFX` dict), music beds, mixing; `core/tts.py`: Kokoro TTS with cache
- `styles/*.py`: one class per channel, with format (size, fps, zoom), `scene_<name>` methods and overlays
To add a scene, add a `scene_<name>(self, cv, label)` method to the style. To add a prop, add
`prop_<name>(cv, pen, p, t, k)` in props.py. Then document it in STORY_FORMAT.md.
