"""Base class for style packs."""
import json
import math

import numpy as np
import skia

from . import audio as A
from .common import clamp, draw_text_outlined, ease_out_back, font, hexc, paint, with_alpha, wrap_text
from .rig import BLOCKY, Pen

SPEC_KEYS = {"type", "skin", "hair", "hair_color", "shirt", "pants", "shoes", "outfit", "detail", "trim", "acc",
             "beard", "beard_color", "hat_color", "cape", "sleeve", "gloves", "number", "short_sleeves", "eyes",
             "grin", "ceiling", "angry", "size_hint", "voice", "speed", "name"}


class Style:
    name = "base"
    W, H, fps = 1080, 1920, 30
    world_w, world_h = 1600, 1920
    ground_y = 1390
    char_scale = 1.0
    prop_scale = 1.0
    geom = BLOCKY
    pen = Pen()
    bg = 0xFF000000
    shadow = 0xFF000000
    flash_color = 0xFFFFFFFF
    voice, speed = "am_michael", 1.1
    gap = 0.1
    lead_in = 0.25
    tail = 1.2
    fade_out = 0.4
    default_shot, default_move = "wide", "push"
    default_trans = "dissolve"
    trans_dur = 0.22
    zoom = {"wide": 1.0, "medium": 1.55, "close": 2.4, "extreme": 3.4}
    captions = True
    caption_words = 2
    talk_gestures = True
    crowd_lift = 60
    spec_keys = SPEC_KEYS
    scene_sfx = "whoosh"
    default_music = "quirky"
    music_db, sfx_db = -24, -10
    crf = 20
    char_h = 560
    head_frac = {"medium": 0.36, "close": 0.40, "extreme": 0.42}  # where the head sits on screen
    head_at = 0.82  # head centre as a fraction of character height
    wide_y = 960

    def wx(self, x):
        return (self.world_w - self.W) / 2 + x * self.W

    def actor_height(self, a):
        g = self.geom
        typ = a.spec.get("type", "person")
        s = self.char_scale * a.s1 * a.depth
        if typ == "creature":
            return 820 * a.spec.get("size", 1.0) * s
        if typ == "dog":
            return 220 * a.spec.get("size", 1.0) * s
        if typ == "bird":
            return 590 * a.spec.get("size", 1.0) * s
        return (g.leg_len + g.torso_h + g.head_h * a.h1) * s

    def head_dx(self, a):
        """Horizontal offset of the head from the feet (non-zero when lying down)."""
        if a.act not in ("lie", "sleep", "fall", "faint") or a.spec.get("type", "person") != "person":
            return 0.0
        g = self.geom
        sc = self.char_scale * a.s1 * a.depth
        return -(g.leg_len * 0.55 + g.torso_h + g.neck + g.head_h * a.h1 / 2) * sc

    def head_box(self, a):
        """(head centre y in world, head height) for framing."""
        g = self.geom
        typ = a.spec.get("type", "person")
        sc = self.char_scale * a.s1 * a.depth
        base = self.ground_y + a.y1
        if typ != "person":
            h = self.actor_height(a)
            return base - h * 0.85, h * 0.25
        hh = g.head_h * a.h1 * sc
        if a.act in ("lie", "sleep", "fall", "faint"):
            return base - g.leg_w * sc, hh
        sit = 0.55 if a.act in ("sit", "cower") else 0.0
        return base - (g.leg_len * (1 - sit) + g.torso_h + g.neck) * sc - hh / 2, hh

    # ---- scene hooks
    def draw_scene(self, cv, name, label):
        cv.clear(self.bg)

    def draw_scene_dynamic(self, cv, name, label, t):
        pass

    def draw_scene_front(self, cv, name, label, t):
        pass

    # ---- npc
    def npc(self, rng, i):
        skins = ["#F2C79B", "#E0A878", "#C68B59", "#8D5A3B", "#F6D7BF", "#B57A4F"]
        shirts = ["#E8344E", "#3B82F6", "#22C55E", "#F59E0B", "#A855F7", "#14B8A6", "#F97316", "#64748B"]
        hairs = ["short", "spiky", "bob", "curly", "bald", "long", "cap", "bun"]
        hc = ["#2A1D17", "#5A3A22", "#C98B3A", "#1C1C1C", "#8B5E3C", "#D9C27A"]
        return {"skin": rng.choice(skins), "shirt": rng.choice(shirts), "hair": rng.choice(hairs),
                "hair_color": rng.choice(hc), "pants": rng.choice(["#24324A", "#3D3D46", "#5A4636", "#1E3A5F"])}

    # ---- overlays
    def make_vignette(self, strength=0.28):
        surf = skia.Surface(self.W, self.H)
        c = surf.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        r = math.hypot(self.W, self.H) / 2
        shader = skia.GradientShader.MakeRadial(
            (self.W / 2, self.H / 2), r, [0x00000000, 0x00000000, with_alpha(0xFF000000, int(255 * strength))], [0, 0.55, 1.0])
        c.drawRect(skia.Rect.MakeWH(self.W, self.H), skia.Paint(Shader=shader))
        return surf.makeImageSnapshot()

    def make_grain(self, n=4, alpha=10):
        imgs = []
        rng = np.random.default_rng(5)
        for _ in range(n):
            arr = np.zeros((self.H // 2, self.W // 2, 4), np.uint8)
            v = rng.integers(0, 255, (self.H // 2, self.W // 2), dtype=np.uint8)
            arr[..., 0] = arr[..., 1] = arr[..., 2] = v
            arr[..., 3] = alpha
            img = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType)
            imgs.append(img)
        return imgs

    def post(self, cv, ls, t, r):
        dark = ls.raw.get("dark", 0) if self.name != "horror" else 0
        if dark:
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF0A0A1E, int(220 * dark))))
        if r.vignette is not None:
            cv.drawImage(r.vignette, 0, 0)
        if r.grain:
            g = r.grain[int(t * self.fps / 3) % len(r.grain)]  # change every 3 frames: cheaper to encode
            cv.drawImageRect(g, skia.Rect.MakeWH(self.W, self.H))

    def draw_caption(self, cv, words, age):
        f = font("ExtraBold", 96)
        text = " ".join(w.replace("*", "") for w in words).upper()
        hot = any("*" in w for w in words)
        sc = 1 + 0.18 * (1 - ease_out_back(clamp(age / 0.12)))
        cv.save()
        y = self.H * 0.70
        cv.translate(self.W / 2, y)
        cv.scale(sc, sc)
        lines = wrap_text(f, text, self.W * 0.86)
        for j, l in enumerate(lines):
            draw_text_outlined(cv, l, 0, j * 104, f, 0xFFFFD21F if hot else 0xFFFFFFFF, 0xFF000000, 16)
        cv.restore()

    def draw_cards(self, cv, ls, t):
        pass

    def music(self, duration, mood, seed=1):
        return A.music_cartoon(duration, mood, seed)

    def chapters(self, story):
        """[(start_s, name)] for YouTube chapters: lines with "chapter": "Name", or a card whose top line is
        "Chapter N" (its text is the name). The first chapter is moved to 0:00 ("Intro" is added if needed).
        Empty unless there are 3+ chapters at least 10 s apart, as YouTube requires."""
        out = []
        for ls in story.lines:
            c = ls.raw.get("card") or {}
            name = ls.raw.get("chapter") or (c.get("text") if str(c.get("top", "")).lower().startswith("chapter") else None)
            if name and (not out or ls.start - out[-1][0] >= 10):
                out.append((round(ls.start, 1), name if name.lower() != name.upper() else name.title()))
        if out and out[0][0] >= 10:
            out.insert(0, (0.0, "Intro"))
        elif out:
            out[0] = (0.0, out[0][1])
        return out if len(out) >= 3 else []

    def write_meta(self, story, out_dir):
        d = story.data
        meta = {"title": d.get("title", story.id), "description": d.get("description", ""),
                "tags": d.get("tags", []), "duration_s": round(story.duration, 1),
                "chapters": self.chapters(story)}
        (out_dir / f"{story.id}.meta.json").write_text(json.dumps(meta, indent=2))
        ch = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in meta["chapters"])
        txt = f"{meta['title']}\n\n{meta['description']}\n\n" + (ch + "\n\n" if ch else "") + \
            " ".join("#" + t.replace(" ", "") for t in meta["tags"])
        (out_dir / f"{story.id}.txt").write_text(txt)
