# Story format

A story is one JSON file. Each entry in `lines` is **one spoken sentence** (narrator or a
character) plus what the camera shows while it's spoken. State carries over from line to
line, so a line only needs to say what *changes*.

```json
{
  "id": "11_my_story",
  "style": "shorts",                       // shorts | horror | history
  "title": "In this town, ... #shorts",    // YouTube title (written to out/<style>/<id>.txt)
  "description": "...",
  "tags": ["animation", "story"],
  "music": "quirky",                       // shorts: quirky | mystery | upbeat. horror: drone. history: mystery
  "narrator": {"voice": "am_michael", "speed": 1.12},   // optional override
  "thumbnail": {"line": 12, "text": "DON'T LOOK UP", "red": "LOOK UP"},  // horror/history only
  "cast": { "bea": {"voice": "af_sky", "skin": "#F6D7BF", "size": 0.5} }, // extra characters
  "format": "series",                      // shorts 61+: series | question | edge (compared by publish.py --ig-report)
  "series": "Mirror Leo",                  // shorts series name, when format is series
  "comment_prompt": "Would you ...? 👇",   // goes right under the title in the Instagram caption and YouTube description
  "lines": [ ... ]
}
```

The shorts channel's recurring cast lives in `stories/shorts/_cast.json` (Leo, Mia, Mom,
Mayor Grubb, Big Tony, Granny Pearl) and is loaded automatically. Any folder can have its own
`_cast.json`. Files starting with `_` or `00_` are skipped when you render a whole folder.

## A line

```json
{
  "who": "narrator",                 // or a cast id; that character's mouth moves
  "text": "In this town, every lie makes your head *bigger*.",   // *word* = yellow caption
  "scene": "street",                 // changing scene clears actors/props (unless "keep": true)
  "label": "BLOCKTON",               // text painted into the scene (shop sign, chalkboard, banner...)
  "shot": "wide",                    // wide | medium | close | extreme
  "focus": "leo",                    // actor id, ["leo","mia"], or a number 0..1 (x position)
  "move": "push",                    // push | pull | punch | pan_left | pan_right | rise | drift | shake
  "actors": [ {actor}, ... ],
  "props":  [ {prop}, ... ],
  "crowd": {"n": 6, "expr": "happy", "act": "cheer"},   // background extras; null to remove
  "rain": {"type": "pizza", "n": 30},                   // things falling from the sky; null to stop
  "sfx": ["pop", {"name": "thud", "at": 0.5}],          // at = fraction of the line (or seconds if > 1.5)
  "flash": true, "shake": true,
  "pause": 0.4,                      // extra silence after this line
  "hold": 1.5,                       // for a line with empty text: seconds to hold the picture
  "trans": "dissolve",               // cut | dissolve | fade (default: dissolve on scene change)
  "clear": true                      // remove all actors/props without changing scene
}
```

### Actor fields
`id` (cast id), `x` (0 = left edge, 1 = right edge of the frame), `y` (pixels, negative = up,
use it for floating or for the ceiling), `expr`, `act`, `enter`/`exit` (`"left"`/`"right"`, they
walk in/out), `head` (head size, 1 = normal, animates with a boing), `size` (whole body),
`look` (`left`/`right`/`camera`/actor id), `facing` (`left`/`right`), `hold` (a prop dict held in
both hands), `delay` (seconds), and any look field (`shirt`, `hair`, `acc`, `beard`...) to change
how they look from that line on. Moving `x` makes them walk there automatically.

**Expressions**: neutral, happy, laughing, smug, shocked, scared, sad, crying, angry, confused,
bored, starstruck, determined, sleepy, dazed, nervous, love, evil, blank, grin, terrified, suspicious

**Acts**: idle, talk, walk, run, sneak, wave, point, jump, cheer, tremble, cry, shrug, think,
facepalm, hold, show, fall, faint, lie, sleep, sit, cower, reach, dance, attack, bow, lurk, still,
crawl, kneel, pray, float, eat. Dogs: idle, walk, run, bark, sit, stare, wag. Birds: idle, walk, run.

### Character look (cast entries)
`type` (person | creature | dog | bird; a dog takes `"breed": "bear"`, `"pig"` or `"cat"`), `voice`, `skin`, `hair` (short, spiky, bob, long, bun,
ponytail, curly, mohawk, cap, beanie, balding, bald, null), `hair_color`, `shirt`, `pants`,
`shoes`, `outfit` (stripe, tie, suit, collar, apron, hoodie, uniform, police, armor, labcoat,
vest, robe, toga, dress, tunic, coat), `trim` (outfit accent colour), `beard` (mustache, beard,
long_beard), `acc` list (glasses, sunglasses, crown, tophat, party, chef, helmet_roman,
helmet_viking, helmet, military_cap, wizard, laurel, hood, turban, bandana, headphones), `cape`,
`number` (printed on the shirt). Creature extras: `eyes` (glow colour), `grin`, `ceiling`.

### Props
`type`, `id` (so later lines can update/remove it), `x`, `y`, `scale`, `text`, plus per-type
options. Numbers belong on objects: any text prop accepts `{n}` with `count_from`/`count_to`
and rolls the number up while the line is spoken. A `\n` in a prop's text starts a new line (lists on a
sign, calendar or chart).

apple, ball, banner, bed, billboard, book, box, burger, button, cake (`candles`), cannon/gun
(`firing`), car (`moving`, `color`), cash (`stacks`), chair, chest (`glow`), clock (`time`,
`spin`), coin, counter (`pole`), door (`open` 0..1), flag, flute (bone flute), gift, hammer, house, lamp, laptop,
letter, meat, mirror, moneybag, phone, pillar (Göbekli Tepe T-pillar, 590 tall), pin (map pin), pizza, plant, potion, ring, screen, scroll,
shield, ship, sign, skull, snowman (`dir` -1/1 = nose side), spear, sword, table, torch, trash,
tree (`"shape": "pine"` = Christmas tree with lights, `"top": "star"`/`"angel"`/`null`, `"lights": false`), trophy, tv.
`"remove": true` takes a prop away; `"silent": true` places it without the pop.

### Sound effects
applause, bass_drop, bell, boing, buzzer, cash, clock, creak, ding, doorbell, drumroll, fall,
footsteps, gasp, heartbeat, honk, jam, knock, phone_buzz, pop, rattle, rise, riser, scratch,
slam, sparkle, splat, static, step, stinger, swoosh_down, thud, tick, whisper, whoosh, zap.
Many are added automatically (pops, boings, whooshes on scene changes, thuds on falls).

## Scenes per style

| style | scenes |
|---|---|
| shorts (1080x1920, 30fps) | street, street_night, park, bedroom, kitchen, classroom, shop, office, town_hall, dream, downtown, hospital, void |
| horror (1920x1080, 24fps) | bedroom, hallway, living_room, kitchen, bathroom, front_door, outside, staircase, basement, closet, car, void |
| horror_shorts (1080x1920, 30fps) | same scenes as horror, cropped vertical: the camera sees the middle quarter of each room, so place actors and props at x 0.1-0.9 |
| history (1920x1080, 24fps) | title, map, wheat_field, outback, office_old, newspaper, army_camp, palace, treasury, garden, river, mountain, dig_site, temple, sea, village, battlefield, olympus, throne_room, museum, desert, cave |
| history_shorts (1080x1920, 30fps) | same scenes as history, cropped vertical (camera sees the middle quarter; x 0.2-0.8), word captions, `lower` top-left, `stat` near the top |

`cave` is a Stone Age cave (ochre paintings above head height, campfire at x ~0.9); use it for prehistory.
`map` labels can start with a shape: `"@australia:Western Australia"`, `@anatolia:`, `@greece:`, `@generic:`.

### Style-only line extras
- **horror** and **horror_shorts**: `"card": {"top": "RULE #1", "text": "DON'T ANSWER", "red": "ANSWER"}` (full-screen rule card),
  horror_shorts only: `"pos": "top"` in the card keeps the room visible and puts the rule in a dark band at the top
  (the scene-first opening; give that line a `scene`, actors and `dark` like any other line),
  `"dark": 0..1` (lights off), `"flicker": true`, `"red": 0..1` (red tint), `"glitch": true`.
- **history** and **history_shorts**: `"card": {"top": "Chapter 2", "text": "Declaring War"}`, `"lower": "Sir George Pearce, Minister of Defence"`,
  `"stat": {"text": "{n}", "count_from": 0, "count_to": 20000, "sub": "emus"}`.
  history_shorts only: `"cta": "Follow for more"` on the end card adds a pulsing red button under it.

## Voices (Kokoro, free and local)
Best quality: af_heart, af_bella, af_nicole, am_michael, am_fenrir, am_puck, bm_george, bf_emma.
Others: af_alloy, af_aoede, af_jessica, af_kore, af_nova, af_river, af_sarah, af_sky, am_adam,
am_echo, am_eric, am_liam, am_onyx, bf_alice, bf_isabella, bf_lily, bm_daniel, bm_fable, bm_lewis.
Blend two with `"am_michael+am_onyx"`. British voices (and blends of only British voices) are read with en-gb pronunciation.

## Writing rules that make the videos work

**Shorts ("In this town")**, 45-60 s, 14-18 lines, about 150 words:
1. Line 1 is the strange rule, already happening on screen ("In this town, ...").
2. Set up the main character's problem in 2-3 lines, with the stakes on an object (counter, sign, screen).
3. Escalate. Each beat is bigger than the last, and characters act out their own dialogue.
4. "You see, ..." explains the rule's hidden logic in the `dream` scene.
5. A twist that is **shown**, not told, and lands on the last line with `"pause": 0.4`.
Every story must be original. Keep it wholesome, and avoid real brands, real people and Roblox names or logos.

From episode 61 on, shorts are written for teens and adults (01-60 were wholesome, aimed younger):
- Drier humor and relatable adult situations (work, money, family group chats, crushes); twists can be bittersweet
  or ironic. Still no gore, swearing or anything mean-spirited.
- `series`: three parts, titled "(Part 1)" etc. Line 1 restates the rule so each part works alone; parts 1-2 end
  on a cliffhanger with a `banner` prop "PART N NEXT" (x 0.5, y -640, scale 0.75) on a wide shot.
- `question`: the last line moves to the `void` scene and asks the viewer to pick a side, with the two options
  on a `screen` prop ("KEEP or THROW?"). The `comment_prompt` asks the same thing.
- `edge`: standalone, the classic structure, but the humor is aimed at adults.
- `choice` ("you decide", Instagram's main format from 73): Part 1 `NN_slug_1.json` has `"choices": {"A": "EAT IT",
  "B": "LEAVE IT"}`, `"ig_ask": "Comment A or B"` (added to the Instagram caption) and ends in the `void` scene with
  both options on `screen` props, a "YOU DECIDE" `banner` and the line "Comment A or B. Most votes decides Part 2."
  Part 2 is two files, `NN+1_slug_2a.json` and `_2b.json`, each with `"choice_of": "<part 1 id>"` and `"branch"`;
  each opens on a `void` "YOU PICKED A: ..." screen, restates the rule, and ends on a YES/NO question. Only the
  branch the comments pick is posted (publish.py). Optional `"choice_default"` breaks a tie (default A).
  **5-part chains** (the standard from 13 Nov): every middle part exists twice (a/b, answering the last vote) and
  both versions ask the *same* next question, so both carry `"choices"`, `"ig_ask"` and a shared
  `"vote": "<id>_N"`; the next part's a/b files have `"choice_of": "<that vote id>"`. Write each pair so both end in
  the same situation (a shared closing block of 2-3 lines), and say "Most votes decides Part N, tomorrow night."
  Part 5a/5b are finales ending on a question that invites a written answer. Optional `"ig_order"` on Part 1
  sets which new story Instagram starts next. Instagram posts only these chains, one reel a day.
- Every episode gets a `comment_prompt` that invites a specific answer (a choice, a confession, a tag).
- A prop meant to float over a head goes at y -740 or higher; text props in close shots need a `focus`
  that keeps them in frame.

**Horror (rules horror)**, 8-12 min, 1,300-1,800 words:
- Second person or first person, calm, specific. Title: "If Your X Ever Does Y... DON'T Z".
- Open on the rule card, then a cold open, then the rules appear one by one as cards.
- Test each rule in a separate night or scene. Escalate with `dark`, `flicker`, `red` and sound.
- Reveal the twist late (the rules weren't what they seemed). End on the title rule card.

**Horror shorts (Rules After Dark, vertical)**, 33-45 s, 12-14 lines, about 120 words:
- Line 1 is the rule card ("If your X... DON'T Y"); the last line repeats it as a loop ("So if your X...").
- Opening test (from 46, 20 Nov): even-numbered shorts open on the scene with `"pos": "top"` and set `"hook": "scene"`;
  the others keep the black card (`"hook": "card"`). The loop line repeats whichever opening the short used.
  Aim for 32-38 s (~100-110 words, 11-12 lines). A twist line needs `"focus": 0.5` or it can crop the creature.
- One rule, tested once, with a twist that is **shown** (the creature, a message, a door) near the end.
- Set `dark` on every line in bright rooms (front_door, outside). Use `"silent_enter": true` for anything
  that appears mid-scene (otherwise it pops in with a cartoon sound) and `"remove": true` on an actor to take it out.
- Vary the premise, room and twist type across episodes (impostor voices are already used in 01, 02 and 04).

**Any long-form**: `"chapter": "Name"` on a line starts a YouTube chapter there (history cards with top "Chapter N"
count too); 3+ chapters, 10 s apart, go in the description.

**History shorts (Wait, That Happened?, vertical)**, 35-45 s, 8-11 lines, about 100-130 words (cut from 45-65 s on 16 Nov; see CLAUDE.md):
- Line 1 is the craziest true fact, already on screen. Then the setup, the turn, a number on a `stat`, the payoff.
- Last line: the card "Wait, that happened? It really did." with the topic. Sources go in the description.
- Hedge anything disputed in the script ("by some accounts", "historians argue").

**History / mythology**, 8-12 min, 1,300-1,800 words:
- True stories only. Verify every number, name and date before writing, and say so when sources disagree.
- Hook (the craziest true fact), then a title card, then 4-6 chapters (`card`), then a payoff line.
- Put numbers on screen with `stat`, names with `lower`, places with `map` + `pin`.
