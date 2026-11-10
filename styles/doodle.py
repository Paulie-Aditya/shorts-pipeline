"""Horror doodle style: 1920x1080 long-form "rules" horror.

White doodle figures on black, a pale grinning creature, red accent text.
Locations: bedroom, hallway, living_room, kitchen, bathroom, front_door,
outside, staircase, basement, closet, car, void.
Line extras: "card" (title/rule card), "dark" (0-1 lights off),
"flicker" (bool), "red" (0-1 red tint).
"""
import math

import skia

from core import audio as A
from core.common import clamp, draw_text_outlined, ease_in_out, ease_out, font, hexc, noise1, paint, seeded, with_alpha, wrap_text
from core.props import (prop_bed, prop_chair, prop_door, prop_lamp, prop_mirror, prop_table, prop_tv, prop_clock,
                        prop_plant, prop_tree, prop_house, prop_car)
from core.rig import DOODLE, Pen, oval_path, poly_path, rrect_path, shape
from core.style import Style

GROUND = 930
WHITE = 0xFFF2F2F2
RED = 0xFFE5262E
BG = 0xFF0E0E10


def ln(w=4.0, c=WHITE, a=255):
    return paint(with_alpha(c, a), stroke=w)


class Doodle(Style):
    name = "horror"
    W, H, fps = 1920, 1080, 24
    world_w, world_h = 2400, 1080
    ground_y = GROUND
    geom = DOODLE
    pen = Pen("doodle", ink=0xFF0E0E10, outline=6, shading=False)
    bg = BG
    shadow = 0xFF000000
    flash_color = 0xFFFFFFFF
    voice, speed = "am_fenrir", 0.98
    gap = 0.5
    lead_in = 0.6
    tail = 3.0
    fade_out = 2.0
    default_trans = "fade"
    trans_dur = 0.7
    zoom = {"wide": 1.0, "medium": 1.45, "close": 2.1, "extreme": 3.0}
    head_frac = {"medium": 0.36, "close": 0.42, "extreme": 0.45}
    char_scale = 1.0
    char_h = 505
    wide_y = 540
    captions = False
    talk_gestures = False
    scene_sfx = "swoosh_down"
    default_music = "drone"
    music_db, sfx_db = -20, -8
    default_move = "drift"
    crf = 20

    def make_vignette(self):
        return super().make_vignette(0.75)

    def make_grain(self):
        return None  # grain looks muddy after YouTube compression and bloats files

    # ------------------------------------------------------------ scenes
    def draw_scene(self, cv, name, label):
        cv.clear(BG)
        fn = getattr(self, f"scene_{name}", None) if name != "sfx" else None
        if fn is None:
            raise KeyError(f"unknown scene '{name}' for horror style")
        fn(cv, label)

    def _room(self, cv, back_l=500, back_r=1900, back_top=180, floor_y=GROUND - 40):
        """One-point perspective room in white lines."""
        W, H = self.world_w, self.world_h
        p = ln(4, WHITE, 200)
        cv.drawRect(skia.Rect.MakeLTRB(back_l, back_top, back_r, floor_y), p)
        for (x0, y0, x1, y1) in ((back_l, back_top, 0, -200), (back_r, back_top, W, -200),
                                 (back_l, floor_y, 0, H + 150), (back_r, floor_y, W, H + 150)):
            cv.drawLine(x0, y0, x1, y1, p)
        for i in range(1, 7):  # floorboards
            y = floor_y + (H - floor_y) * (i / 7) ** 1.6
            cv.drawLine(0, y, W, y, ln(2, WHITE, 45))

    def _window(self, cv, x, y, w, h, moon=True):
        cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint(0xFF15172A))
        if moon:
            g = skia.Paint(AntiAlias=True, Color=0x40FFFFFF)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 25))
            cv.drawCircle(x + w * 0.7, y + h * 0.3, 45, g)
            cv.drawCircle(x + w * 0.7, y + h * 0.3, 32, paint(0xFFEDEDED))
        cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), ln(6))
        cv.drawLine(x + w / 2, y, x + w / 2, y + h, ln(5))
        cv.drawLine(x, y + h / 2, x + w, y + h / 2, ln(5))

    def _place(self, cv, fn, x, y=GROUND, s=1.0, **p):
        cv.save()
        cv.translate(x, y)
        cv.scale(s, s)
        fn(cv, self.pen, p, 0, 1)
        cv.restore()

    def scene_bedroom(self, cv, label):
        self._room(cv)
        self._window(cv, 1050, 300, 300, 260)
        self._place(cv, prop_bed, 1750, GROUND + 20, 1.25, color="#DDDDDD", frame="#BBBBBB")
        self._place(cv, prop_table, 700, GROUND, 0.55)
        self._place(cv, prop_lamp, 700, GROUND - 175 * 0.55, 0.55)
        cv.drawRect(skia.Rect.MakeXYWH(420, 260, 150, 600), ln(4, WHITE, 160))  # closet door edge
        cv.drawCircle(545, 560, 8, paint(WHITE))

    def scene_hallway(self, cv, label):
        W = self.world_w
        p = ln(4, WHITE, 200)
        vx, vy = 1200, 470
        cv.drawRect(skia.Rect.MakeLTRB(1080, 330, 1320, 640), p)
        for (x, y) in ((0, -100), (W, -100), (0, 1180), (W, 1180)):
            cv.drawLine(vx + (x - vx) * 0.1, vy + (y - vy) * 0.1, x, y, p)
        cv.drawLine(1080, 330, 0, -100, p); cv.drawLine(1320, 330, W, -100, p)
        cv.drawLine(1080, 640, 0, 1180, p); cv.drawLine(1320, 640, W, 1180, p)
        for side in (-1, 1):  # side doors in perspective
            for k, (d0, d1) in enumerate(((0.25, 0.45), (0.6, 0.78))):
                def P(f, top):
                    x = vx + side * (120 + (1200 - 120) * f)
                    y_top = 330 - (330 + 100) * f
                    y_bot = 640 + (1180 - 640) * f
                    return x, (lerp_(y_top, y_bot, 0.12) if top else y_bot - (y_bot - y_top) * 0.02)
                x0, t0 = P(d0, True); x1, t1 = P(d1, True)
                _, b0 = P(d0, False); _, b1 = P(d1, False)
                path = poly_path([(x0, t0), (x1, t1), (x1, b1 - 40), (x0, b0 - 20)])
                cv.drawPath(path, paint(0xFF141416))
                cv.drawPath(path, ln(4))
        cv.drawRect(skia.Rect.MakeLTRB(1150, 380, 1250, 640), paint(0xFF050505))
        cv.drawRect(skia.Rect.MakeLTRB(1150, 380, 1250, 640), ln(3, WHITE, 180))
        if label:
            f = font("Black", 40)
            cv.drawString(label, 1200 - f.measureText(label) / 2, 300, f, paint(WHITE))

    def scene_living_room(self, cv, label):
        self._room(cv)
        self._window(cv, 650, 300, 320, 280)
        # couch
        cv.save(); cv.translate(1500, GROUND)
        shape(cv, self.pen, rrect_path(-330, -260, 660, 120, 30), "#CCCCCC")
        shape(cv, self.pen, rrect_path(-360, -170, 720, 150, 30), "#DDDDDD")
        for x in (-380, 300):
            shape(cv, self.pen, rrect_path(x, -230, 80, 210, 30), "#CCCCCC")
        cv.restore()
        self._place(cv, prop_tv, 2050, GROUND, 0.9, screen="#202020", text="")
        self._place(cv, prop_lamp, 380, GROUND, 1.0, color="#EEEEEE")
        self._place(cv, prop_clock, 1200, 440, 0.6, time="3:13")

    def scene_kitchen(self, cv, label):
        self._room(cv)
        cv.save()
        shape(cv, self.pen, rrect_path(500, 640, 1400, 250, 6), "#CCCCCC")
        shape(cv, self.pen, rrect_path(490, 620, 1420, 30, 6), "#EEEEEE")
        for x in range(520, 1880, 230):
            cv.drawRect(skia.Rect.MakeXYWH(x, 670, 200, 190), ln(3, 0xFF000000, 160))
        shape(cv, self.pen, rrect_path(1950, 230, 330, 700, 20), "#E5E5E5")
        cv.drawLine(1950, 470, 2280, 470, paint(0xFF111111, stroke=5))
        cv.restore()
        self._window(cv, 1000, 270, 380, 260)
        self._place(cv, prop_table, 900, GROUND + 60, 1.1, color="#DDDDDD")
        self._place(cv, prop_chair, 640, GROUND + 60, 0.9, color="#DDDDDD")
        cv.save(); cv.translate(1160, GROUND + 60); cv.scale(-0.9, 0.9)
        prop_chair(cv, self.pen, {"color": "#DDDDDD"}, 0, 1); cv.restore()

    def scene_bathroom(self, cv, label):
        self._room(cv)
        for x in range(500, 1900, 70):
            cv.drawLine(x, 180, x, 890, ln(1.5, WHITE, 40))
        for y in range(180, 890, 70):
            cv.drawLine(500, y, 1900, y, ln(1.5, WHITE, 40))
        self._place(cv, prop_mirror, 1200, 640, 1.2)
        cv.save(); cv.translate(1200, GROUND)
        shape(cv, self.pen, rrect_path(-200, -300, 400, 70, 16), "#EEEEEE")
        shape(cv, self.pen, rrect_path(-40, -240, 80, 240, 10), "#DDDDDD")
        cv.restore()

    def scene_front_door(self, cv, label):
        self._room(cv, 300, 2100)
        self._place(cv, prop_door, 1200, GROUND - 40, 1.65, color="#DDDDDD", frame="#BBBBBB")
        cv.drawCircle(1200, 360, 14, paint(0xFF111111))
        cv.drawCircle(1200, 360, 14, ln(3))
        for x in (620, 700, 780):  # coat hooks
            cv.drawLine(x, 350, x, 380, ln(6))
        cv.save(); cv.translate(700, 380)
        shape(cv, self.pen, rrect_path(-60, 0, 120, 300, 40), "#AAAAAA")
        cv.restore()
        shape(cv, self.pen, rrect_path(1060, GROUND - 40, 280, 22, 8), "#888888")

    def scene_outside(self, cv, label):
        g = skia.Paint(AntiAlias=True, Color=0x30FFFFFF)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
        cv.drawCircle(1900, 200, 120, g)
        cv.drawCircle(1900, 200, 70, paint(0xFFEDEDED))
        rng = seeded("hstars")
        for _ in range(70):
            cv.drawCircle(rng.uniform(0, 2400), rng.uniform(0, 500), rng.uniform(1, 2.5), paint(0x99FFFFFF))
        for x, s in ((150, 1.3), (450, 1.0), (2050, 1.2), (2300, 1.4)):
            self._place(cv, prop_tree, x, GROUND, s, color="#BBBBBB")
        self._place(cv, prop_house, 1200, GROUND - 10, 1.5, color="#DDDDDD", roof="#AAAAAA", lit=False)
        cv.drawLine(0, GROUND, 2400, GROUND, ln(4, WHITE, 200))
        pp = poly_path([(1150, GROUND), (1250, GROUND), (1500, 1080), (900, 1080)])
        cv.drawPath(pp, ln(3, WHITE, 120))

    def scene_staircase(self, cv, label):
        self._room(cv)
        x, y = 600, GROUND
        for i in range(10):
            nx, ny = x + 110, y - 70
            cv.drawLine(x, y, x, ny, ln(5)); cv.drawLine(x, ny, nx, ny, ln(5))
            x, y = nx, ny
        cv.drawLine(600, GROUND - 200, 1700, GROUND - 900, ln(5))
        for i in range(12):
            bx = 640 + i * 92
            by = GROUND - 200 - i * 57
            cv.drawLine(bx, by, bx, by + 190, ln(3, WHITE, 180))
        cv.drawRect(skia.Rect.MakeXYWH(1700, 0, 300, 230), paint(0xFF050505))

    def scene_basement(self, cv, label):
        self._room(cv, 450, 1950, 120)
        for x in (700, 1200, 1700):
            cv.drawLine(x, 120, x, 890, ln(8, WHITE, 120))
        cv.drawLine(1200, 120, 1200, 260, ln(2))
        g = skia.Paint(AntiAlias=True, Color=0x30FFF6C8)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 80))
        cv.drawCircle(1200, 300, 200, g)
        cv.drawCircle(1200, 280, 22, paint(0xFFFFF6C8))
        for (x, w, h) in ((550, 220, 160), (800, 160, 120), (1600, 260, 200)):
            shape(cv, self.pen, rrect_path(x, GROUND - 40 - h, w, h, 6), "#BBBBBB")

    def scene_closet(self, cv, label):
        cv.drawRect(skia.Rect.MakeLTRB(500, 0, 1900, 1080), paint(0xFF060606))
        for x in range(560, 1860, 120):
            cv.drawLine(x, 0, x, 1080, ln(10, WHITE, 230))
            cv.drawLine(x, 0, x, 1080, paint(0xFF000000, stroke=6))
        cv.drawRect(skia.Rect.MakeLTRB(500, 0, 1900, 1080), ln(8))

    def scene_car(self, cv, label):
        rng = seeded("road")
        cv.drawRect(skia.Rect.MakeLTRB(0, 0, 2400, 1080), paint(0xFF08080A))
        cv.drawPath(poly_path([(300, 1080), (1150, 420), (1250, 420), (2100, 1080)]), paint(0xFF151517))
        for i in range(6):
            y = 440 + (i / 6) ** 1.8 * 640
            cv.drawLine(1200, y, 1200, y + 20 + i * 8, ln(4 + i, WHITE, 200))
        # dashboard + windscreen frame
        cv.drawPath(poly_path([(0, 0), (500, 0), (300, 760), (0, 760)]), paint(0xFF0B0B0C))
        cv.drawPath(poly_path([(2400, 0), (1900, 0), (2100, 760), (2400, 760)]), paint(0xFF0B0B0C))
        cv.drawRect(skia.Rect.MakeLTRB(0, 760, 2400, 1080), paint(0xFF0B0B0C))
        cv.drawLine(300, 760, 2100, 760, ln(5))
        cv.drawLine(500, 0, 300, 760, ln(5)); cv.drawLine(1900, 0, 2100, 760, ln(5))
        cv.drawCircle(900, 1010, 200, ln(14))
        cv.drawRect(skia.Rect.MakeXYWH(1120, 40, 260, 70), ln(5))

    def scene_void(self, cv, label):
        if label:
            f = font("Black", 120)
            for j, l in enumerate(wrap_text(f, label.upper(), 1700)):
                cv.drawString(l, 1200 - f.measureText(l) / 2, 520 + j * 130, f, paint(WHITE))

    # ------------------------------------------------------------ dynamic & post
    def draw_scene_dynamic(self, cv, name, label, t):
        if name == "car":
            for i in range(4):
                k = ((t * 0.6 + i / 4) % 1)
                y = 440 + k ** 1.8 * 640
                w = 4 + 14 * k
                cv.drawLine(1200, y, 1200, y + 10 + 60 * k, ln(w))

    def post(self, cv, ls, t, r):
        L = ls.raw
        lt = t - ls.start
        dark = L.get("dark", 0)
        if L.get("flicker"):
            n = noise1(t * 9, 4)
            dark = max(dark, 0.75 if n > 0.35 else 0.0)
        if dark:
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF000000, int(235 * dark))))
        red = L.get("red", 0)
        if red:
            p = paint(with_alpha(0xFF8A0008, int(110 * red * (0.8 + 0.2 * math.sin(t * 4)))))
            p.setBlendMode(skia.BlendMode.kMultiply)
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF6A0006, int(80 * red))))
        super().post(cv, ls, t, r)
        if L.get("glitch") and lt < 0.5 and int(t * 24) % 3 == 0:
            rng = seeded(int(t * 24))
            for _ in range(6):
                y = rng.uniform(0, self.H)
                cv.drawRect(skia.Rect.MakeXYWH(0, y, self.W, rng.uniform(3, 30)), paint(with_alpha(WHITE, 60)))

    def draw_cards(self, cv, ls, t):
        c = ls.raw.get("card")
        if not c:
            return
        lt = t - ls.start
        dur = ls.end - ls.start
        a = clamp(lt / 0.35) * clamp((dur - lt) / 0.35)
        full = c.get("full", True)
        if full:
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF000000, int(235 * a))))
        top, text, red = c.get("top", ""), c.get("text", ""), c.get("red", "")
        sc = 1 + 0.04 * ease_out(clamp(lt / max(1, dur)))
        cv.save()
        cv.translate(self.W / 2, self.H / 2)
        cv.scale(sc, sc)
        if top:
            f = font("ExtraBold", 54)
            cv.drawString(top, -f.measureText(top) / 2, -150, f, paint(with_alpha(0xFFBBBBBB, int(255 * a))))
        f = font("Black", 118)
        self._two_tone(cv, text, red, 0, 10, f, a, self.W * 0.86)
        cv.restore()

    def _two_tone(self, cv, text, red, x, y, f, a, max_w):
        """Draw text with the substring `red` in red (thumbnail style)."""
        lines = wrap_text(f, text.upper(), max_w)
        lh = f.getSize() * 1.08
        y0 = y - (len(lines) - 1) * lh / 2 + f.getSize() * 0.35
        redw = red.upper().split() if red else []
        for j, l in enumerate(lines):
            words = l.split()
            total = f.measureText(l)
            cx = x - total / 2
            for w in words:
                col = RED if any(rw.strip(".,!?'") == w.strip(".,!?'") for rw in redw) else WHITE
                cv.drawString(w, cx, y0 + j * lh, f, paint(with_alpha(col, int(255 * a))))
                cx += f.measureText(w + " ")

    def thumbnail(self, cv, spec):
        """Overlay thumbnail text onto a rendered frame (1280x720 canvas)."""
        f = font("Black", 132)
        text, red = spec.get("text", ""), spec.get("red", "")
        cv.save()
        y = 600 if spec.get("pos") == "bottom" else 120
        cv.drawRect(skia.Rect.MakeXYWH(0, y - 120, 1280, 260), paint(0x99000000))
        self._two_tone(cv, text, red, 640 if spec.get("align") != "left" else 330, y, f, 1.0, 1200)
        cv.restore()

    def music(self, duration, mood, seed=1):
        return A.music_horror(duration, seed)


def lerp_(a, b, t):
    return a + (b - a) * t


STYLE = Doodle()
