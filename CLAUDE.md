# Toon Factory: notes for Claude Code

This repo turns story JSON files into finished animated videos for the YouTube channels Rules After Dark and
Wait, That Happened? (Blockton, on YouTube and Instagram, is stopped; see below).
Read `STORY_FORMAT.md` before writing or editing any story; it lists every scene, prop,
expression, act and sound effect the engine supports. Don't invent names that aren't listed.

## Commands
- Setup (once per machine): `pip install -r requirements.txt && python setup.py` (needs ffmpeg)
- Check a story quickly: `python make_video.py stories/<style>/<file>.json --stills`, then look at
  `out/<style>/<id>_stills/*.png` (one frame per line, plus the thumbnail for long-form)
- Render: `python make_video.py stories/<style>/<file>.json` (or a folder, with `--jobs N --skip-existing`)
- Shorts compilation: `python compile.py out/shorts/*.mp4 -o out/compilation_NN.mp4`
- Stats dashboard: `python dashboard.py` writes out/dashboard/*.json (read-only), then upload them to the
  "Toon Factory Channels" artifact (https://claude.ai/artifact/BFr9irqd41XQ2Hc8eBZQFu) and repoint its datasets.

## Making a new episode (the usual request)
1. Look at the existing files in `stories/<style>/` and don't repeat a premise.
2. Write `stories/<style>/NN_slug.json` (next number). Shorts reuse `stories/shorts/_cast.json`.
3. Run `--stills` and look at every PNG: faces above the caption band, nothing cropped,
   props readable, no overlapping text. Fix and re-check before the full render.
4. Render, then report the mp4 path and the `.txt` (title, description, tags).

## Channel rules
- **3 Shorts per channel per UTC day, at most** (18 Nov finding): on both channels the first 3 uploads of a UTC day
  (05:30-05:29 IST) got ~600-1,400 views and every 4th or later got 0-60, i.e. YouTube never showed them. `--slots`
  and `--max-per-day` count UTC days. The 17 never-shown shorts were re-queued: their old records are kept as
  `<id>#1` (`unshown`), and the re-post waits until the old copy is private and the record says `"hidden": true`.
- **shorts / Blockton Stories: STOPPED 22 Nov 2026.** The Instagram account was removed and the user sees no ROI
  there; with YouTube Blockton already dropped (14 Nov), Blockton has no outlet. `publish-instagram.yml` has no
  schedule and is disabled on GitHub, and its cron-job.org job is gone (the vote chain had silently stalled since
  17 Nov on Graph API error 100/33). Don't write Blockton episodes or Instagram work unless the user restarts it;
  the notes below are history.
  "In this town, ..." premise in line 1, escalation, a "You see," explanation
  in the `dream` scene, then a twist that is shown on screen. 13-18 lines, 35-55 s. Original.
  Never use Roblox's name, logo or avatars; the cast is our own.
  Posted as Instagram reels once a day at 21:00 IST (`publish-instagram.yml`, `--slots`, `videos` release).
  **Blockton on YouTube was dropped on 14 Nov 2026** (user: no way to monetise it there; Instagram builds the
  audience). `publish.yml` has no schedule now, and its cron-job.org job is gone. Don't make YouTube-only Blockton work.
  GitHub's cron is unreliable here (Instagram's never fired, others ran hours late or not at all), so cron-job.org
  starts the workflows at each slot + 20 min (`external_timer.py --setup` / `--status`; keys in secrets/). Every
  workflow uses `--slots`, so extra or late starts are harmless. Keep JOBS in external_timer.py in step with SLOTS.
  On GitHub, Instagram reels are created from a signed `video_url` to the release asset: rupload.facebook.com
  rejects uploads from GitHub's machines (ProcessingFailedError), though it works from the Mac.
  Instagram captions copy the hand-posted ones (they got ~35 likes; the long auto caption on 15 got 1): one line,
  the title without emoji, then `#roblox #story`. No description, comment prompt or tag pile (the one exception:
  a "you decide" Part 1 adds its short `ig_ask`, "Comment A or B").
  **From episode 61 on** (01-60 stay as they are): written for teens and adults, not kids. Drier humor, sharper or
  bittersweet twists (still no gore). Every episode has a `comment_prompt` (YouTube description only) and a `format` tag, and the formats are
  an ongoing test, compared with `python publish.py --ig-report`:
  `series` (3 parts with part numbers and a cliffhanger, "PART N NEXT" banner), `question` (ends by asking the
  viewer to pick a side), `edge` (standalone, adult/relatable humor). Make more of whichever format wins on follows
  and comments, not just views. 61-72 were the first test batch (2026-11-11).
  **Instagram is the focus for Blockton** (YouTube Blockton hasn't picked up). Reels get ~2k views and ~30 likes but
  almost no comments or follows (6 followers on 13 Nov), so from 73 on the main format is `choice` ("you decide"):
  Part 1 ends on an A/B choice ("Comment A or B. Most votes decides Part 2."), and Part 2 exists twice
  (`NN_slug_2a` / `_2b`, with `choice_of` + `branch`). 16h after Part 1 goes up on Instagram, publish.py counts the
  A/B comments (one vote per account) and only the winning branch is ever posted, on both platforms; the result
  is in published.json under `choices`. Each Part 2 opens on "YOU PICKED A: ..." and ends on a YES/NO question.
  73-80 were the first four (2026-11-13), generated by a script; keep them varied.
  **Instagram is now only the vote chain** (user, 13 Nov: 73's "Comment A or B" got 8 comments in 1.4h vs 0-3
  before): one reel a day at 21:00 IST; ~24h later (never under CHOICE_WAIT_H = 12h) the comments are counted
  and the winning next part goes up at the next day's 21:00. Nothing else posts there while a vote is open; after a
  finale the next story's Part 1 goes up. Classic/series episodes no longer go to Instagram. YouTube gets each
  chain reel only after it's been on Instagram. **Every story is 5 parts** (user, 13 Nov): Parts 1-4 end on A/B,
  Part 5 is the finale. Both versions of a part end on the same next question (shared `vote` id), so a 5-parter
  is 9 videos. 74 The Last Slice (its "eat it" path stops at Part 3), 81-83 The Group Chat and 84-86 The Lie Tax
  are 5-parters; 75-80 (Mayor Swap, Unsent Text, Power Machine) are still 2-parters and need converting before
  they come up (~28 Nov). `ig_order` on a Part 1 moves a story up the Instagram queue. A 5-parter covers 5 days.
- **horror / Rules After Dark**: "If your X ever does Y... DON'T Z". Rule cards, nights that test each rule,
  a late twist, ending on the title card. Aim for 1,300-1,800 words (8+ min) for mid-roll ads. No gore.
- **horror_shorts / Rules After Dark Shorts**: one rule, one test, a twist shown on screen, ending on the rule card again
  so it loops. 12-14 lines, 33-45 s. See the horror shorts rules in STORY_FORMAT.md. Posted by
  `.github/workflows/publish-horror.yml` (`python publish.py --channel horror`, videos on the `horror-videos` release),
  3 a day, each live at its own slot: 09:30/13:00/17:00 IST, one per active window (9-11, 12-2, 5-6). It was 5 a day
  until 15 Nov, but every channel's 4th and 5th short of a day got under 30 views (13 of 13), whatever the hour.
  First numbers (11 Nov, ~1h after posting): 04 fifth door 204 views, 01 fourteen stairs 147, the rest under 5.
  Both winners hook on a familiar count in your own house being off by one; 11-30 use that hook for about half.
  13 Nov (23 subs, 3.1k views): 01 stairs 1,360, 08 sleepwalking sister 1,000, 04 fifth door 877, 13 extra
  toothbrush 665 in 8h (fastest), 12 reflection blinks 443, 11 extra chair 327. The shorts once listed as topic flops
  (3 AM text, wrong moon, warm closet, wifi device, dog at closet...) were all the 4th/5th upload of a UTC day, which
  YouTube never showed (see "3 per UTC day" below), so they say nothing about the topic. The user: keep making the
  tried and tested kind, no format experiments here. 31-45 (13 Nov) = off-by-one counts at home, family acting
  wrong at night, and sequels to 01 and 04. **20 Nov:** reach halved from 16 Nov; the Analytics API's `engagedViews`/`views` (share of plays not
  swiped straight past) fell from 45-55% to 19-39% while history held 55-60%. 46-60 test the opening: half open on
  the room with the rule in a top band (`"hook": "scene"`), half on the usual black card (`"hook": "card"`), all
  32-35 s. Compare the two groups on engaged/views before writing 61+.
  **28 Nov:** by public views (the Analytics API needs a sign-in the tokens don't have), scene-first won narrowly:
  mean ~860 vs ~740, median ~980 vs ~830, likes/view 2.2% vs 2.0%. So 61-72 all open on the scene. 45 third name
  (3,350 views) is the channel's best; 61 is its sequel. 61-72 = family acting wrong at night plus counts off by one
  (calendar, dollhouse, chore chart, family chat, location app, doorbell camera). 53/54/57 dipped to ~200-300.
  **7 Dec:** the queue ran dry on 2 Dec (and the token had expired), so 73-237 are now written and uploaded, enough for 3 a day
  until 31 Jan 2027 (all on the `horror-videos` release): Christmas, New Year, then winter in the family home. Write the
  next batch (238+) before ~30 Jan; check `ls stories/horror_shorts/` so a premise isn't repeated.
- **horror long-form / Rules After Dark** (user, 14 Nov: shorts pull people in, long-form earns). **PAUSED 20 Nov** (user):
  the long-forms got 4-39 views, so no schedule or timer job until a Short breaks out; the workflows run by hand only. Was: one 8-12 min video a
  week, Saturday 19:00 IST (`publish-horror-long.yml`, `--channel horror_long`, same sign-in as the shorts). Must run
  8:00+ (mid-roll ads); check with `Story(...).duration`. Mark chapters with `"chapter": "Night One"` on lines; they go
  in the description. Long-form videos live on the `longform-videos` release with `<id>_thumb.png` (set as the
  custom thumbnail; needs a phone-verified channel) and `<id>.meta.json` (chapters). 01 Don't Answer posts 14 Nov.
  Stick to what works on the shorts: the family home, counts off by one, family acting wrong at night.
- **history / Wait, That Happened?** (second channel, 14 Nov): same model as Rules After Dark. Shorts
  (`stories/history_shorts`, style `history_shorts`, vertical, 35-45 s, 8-11 lines, ~100-130 words; 2-word captions)
  **Why 35-45 s** (16 Nov, YouTube Analytics API): history shorts kept only 50-55% average view vs 72-81% for the
  horror winners, and half the viewers left in the first ~14 s (relative retention ~0.2 there). Every short on both
  channels stalls at ~1-1.4k views (the first test pool), so 14-39 were trimmed from 52-63 s to 33-47 s: payoff in
  line 1, cut setup. Compare 14+ against 01-13 on average view % and subs gained before writing the next batch. 3 a day at 10:00/15:00/20:00 IST (5 a day 14-15 Nov; cut to 3 for the same reason as Rules After Dark)
  (`publish-history.yml`, `--channel history`, `history-videos` release; **18-21 Nov time test**, user: still 3 per UTC
  day, one of them moved to a US time each day via `;MM-DD=...` in the slots; compare each test short with that day's
  others, then drop the dated slots, their crons and the "History test slots" timer job), plus one long-form a week (**paused 20 Nov**, see horror long-form), Sunday 19:00 IST
  (`publish-history-long.yml`, `--channel history_long`, `longform-videos`). 01 Emu War went up Mon 16 Nov 20:36 IST (4:56,
  posted early by hand at the user's request; too short for mid-rolls; the user expects more from history long-form than
  horror's). Category Education. Sign-in:
  `secrets/youtube_token_history.json` and the `YOUTUBE_TOKEN_HISTORY` secret. Shorts end on the card
  "Wait, that happened? It really did. Follow for more history that sounds fake." with `"cta": "Follow for more"`
  (user, 15 Nov: views but few subs; 08 and 10 onward have it, 09 went out without it), and list their sources in the description. Tease each week's long-form topic
  in a short. True stories only: web-search and verify every name, date and number; when sources disagree, say so
  in the script (or pick a hedged figure). Long-form: 1,300-1,800 words, chapters via `card` ("Chapter N").
  The vertical style redraws `title` and `newspaper` to fit; keep stat boxes off faces (they sit at y 400).
  Narrator: its own voice, the blend `bm_george+bm_fable` (British, en-gb, set in styles/flat*.py; user's pick,
  14 Nov), so it doesn't share a stock voice with Blockton (am_michael) or Rules After Dark (am_fenrir). Keep each
  channel's voice distinct and don't override it per story (YouTube's inauthentic-content review).
  Scene gotchas: `desert` always has pyramids (Egypt only; use `outback` for other deserts), `ship` is a sailing ship
  (no modern navies), a `hold` stays in the hands until `"hold": null`, and long map labels get clipped.
  01-09 (14 Nov) and 10-39 (14 Nov, topics: Violet Jessop ... mammoths and pyramids) are written; at 5 a day,
  39 shorts last until about 25 Nov, so write the next batch before then. Don't repeat a topic.
  **Prehistory test (22 Nov, user)**: 40-44 (`"format": "prehistory"`; stone-age surgery, birch-pitch gum,
  Ice Age dentists, the Hohle Fels flute, Göbekli Tepe) try the "ancient humans" niche that grew fastest among
  2D faceless channels in 2026 (Axen, Mack: ~60-95k subs within months). They use the new `cave` scene and the
  `flute` and `pillar` props. Compare them with 31-39 on views, average view % and subs gained before writing more;
  if they win, give the niche more slots (or its own channel). Vary the titles: copycat "How did ancient
  humans..." titles are already wearing thin.
  **Share test (23 Nov, user)**: 45-47 (`"format": "myth"`; Columbus and the flat Earth, Einstein failing maths,
  "let them eat cake") are myths people repeat, written to be sent on: the second-last line is "Send this to ...".
  The idea comes from Instagram "X vs Y" reels whose hits ran on shares (2.4 lakh shares on a 5.5 crore-view reel).
  Compare their shares (Analytics API `shares`) and subs gained with 14, 22, 34 and 38, the earlier myth shorts.
  Already-used myths: Napoleon's height, Viking helmets, Nero's fiddle, War of the Worlds, plus these three.
  **48-56 (28 Nov)**: prehistory 40-44 averaged ~940 views vs ~740 for 31-39 (~990 leaving out 37-39, which YouTube
  barely showed), and myths 45-47 hit ~750-1,100 in their first 30 h, so neither format clearly won (every short still
  stalls at ~1k). 48-56 split them three ways: prehistory (Blombos hashtag, Bonn-Oberkassel puppy, White Sands
  footprints), myth (iron maiden, Salem burnings, Franklin's turkey) and classic (Timothy Dexter, Pig War,
  Tambora/Frankenstein). Cher Ami was dropped: the Lost Battalion link is disputed. Myths used now also include
  the iron maiden, Salem burnings and Franklin's turkey.
  **7 Dec:** 57-221 are written and uploaded, enough for 3 a day until 31 Jan 2027 (`history-videos`), still split
  prehistory / myth / classic. Myths used now also include Viking hygiene and skull cups, gladiators (survival,
  thumbs down), Coca-Cola Santa, Xmas, candy canes, Boxing Day, lemmings, Cleopatra, ninjas, Marco Polo's pasta,
  Crapper, the Great Wall from space, Shackleton's ad, Salieri, Auld Lang Syne, Y2K, pyramid slaves, frozen Disney,
  Mussolini's trains, painted Greek statues, Vikings before Columbus, Galileo's dungeon, Edison's bulb, buried
  treasure, Ford's car, medieval water, Mozart's Twinkle, Cinco de Mayo, Betsy Ross, knights and cranes, fortune
  cookies, plague doctors, Victorian post-mortem photos, chastity belts, Pilgrim buckles, the cherry tree, the
  Sphinx's nose, Franklin's kite, Spartan babies, et tu Brute and the Gettysburg envelope. Write 222+ before ~30 Jan.
  More gotchas: a `bird` renders as a big ostrich-like bird (no eagles), there is no rabbit (the `cat` breed reads
  as a cat), dark beards on dark skin read as masks, and `act="lie"` gets cropped (use `sit`).
- **YouTube sign-ins**: the Google OAuth app (Cloud project "Youtube-Automation") was in Testing, so every sign-in
  died after 7 days (`invalid_grant`; posting stopped 2-7 Dec and 14-16 Dec). It was moved to **In production** on
  16 Dec 2026 (unverified, which is fine for the owner's own channels). Its homepage and privacy policy, which
  production requires, are on GitHub Pages from the public repo `Paulie-Aditya/channels-oauth`; don't delete it. Renew:
  `python publish.py --login youtube --channel horror|history`, then `gh secret set YOUTUBE_TOKEN_HORROR|_HISTORY`.
- **The repo is PUBLIC since 17 Dec 2026** (user): the private repo ran out of Actions minutes (jobs refused with a
  billing error), and public repos get standard runners free. Never commit credentials: they stay in `secrets/`
  (git-ignored) and GitHub Actions secrets. The release videos (the queue) and run logs are public too.
- Profile pictures: `assets/branding/*_profile.png` (made by `assets/branding/pfp.py`); uploaded by hand in
  YouTube Studio (the API can't set them).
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
