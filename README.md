# Toon Factory: animated videos from a story file

Three faceless YouTube channels, one pipeline. You write (or ask Claude for) a story JSON;
`make_video.py` turns it into a finished, voiced, scored, captioned MP4. Everything runs
locally and free: Kokoro-82M for voices, procedurally generated music and sound effects,
and Skia for the animation. Nothing is downloaded per video and nothing is licensed.

| channel | style pack | format | example |
|---|---|---|---|
| **Blockton Stories**: "In this town..." comedy shorts | `shorts` (blocky toon town) | 1080x1920 Shorts, 35-55 s | `stories/shorts/01_lie_head.json` |
| **Rules After Dark**: rules horror | `horror` (white doodles on black) | 1920x1080, 8-12 min | `stories/horror/01_basement_voice.json` |
| **Rules After Dark**: horror shorts | `horror_shorts` (same look, vertical, captions) | 1080x1920 Shorts, 33-45 s | `stories/horror_shorts/01_fourteen_stairs.json` |
| **Wait, That Happened?**: true history & myths | `history` (flat explainer) | 1920x1080, 8-12 min | `stories/history/01_emu_war.json` |
| **Wait, That Happened?**: history shorts | `history_shorts` (same look, vertical, captions) | 1080x1920 Shorts, 45-65 s | `stories/history_shorts/01_emu_war.json` |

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

## Post to YouTube and Instagram

```bash
pip install google-api-python-client google-auth-oauthlib requests
python publish.py --login youtube          # once: browser sign-in, saves a refresh token
python publish.py --login instagram        # once: paste a token from the Meta app; also sets the GitHub secret
python publish.py --mark 01-10             # once: record episodes you already posted by hand
python publish.py --status                 # posted / next / missing videos
python publish.py --count 3 --dry-run      # preview the next run
python publish.py --count 3                # post the next 3 episodes to both platforms
```

Credentials go in `secrets/` (git-ignored): `youtube_client_secret.json` (Google Cloud OAuth
client, Desktop app) and `instagram.json` (`{"user_id": "...", "access_token": "..."}`, optional
`"caption_footer"`). What's been posted is recorded in `published.json`, so nothing goes up twice.

**Posting runs on GitHub Actions**, so the Mac can be off, and every video is published live (never
YouTube-scheduled). Blockton is Instagram-only since 14 Nov 2026: `publish-instagram.yml` posts one vote-chain reel
a day at 21:00 IST (`publish.yml`, the old Blockton YouTube poster, has no schedule now; manual runs only). Videos live on the
private `videos` release; credentials are the repo secrets `YOUTUBE_TOKEN` (contents of
`secrets/youtube_token.json`) and `INSTAGRAM_JSON` (contents of `secrets/instagram.json`).
New videos: `gh release upload videos out/shorts/NN_*.mp4`. Run it by hand: Actions → publish → Run workflow.
Rules After Dark also gets one long-form video a week (Saturday 19:00 IST, `publish-horror-long.yml`), and
Wait, That Happened? posts 5 history shorts a day (10:00, 12:30, 15:00, 17:30, 20:00 IST, `publish-history.yml`) plus a
long-form every Sunday 19:00 IST (`publish-history-long.yml`). Long-form uploads set the custom thumbnail and
chapter timestamps; their files go on the `longform-videos` release (`<id>.mp4`, `<id>_thumb.png`, `<id>.meta.json`).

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
