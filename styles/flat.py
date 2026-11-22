"""Flat explainer style (history & mythology): 1920x1080 long-form.

Clean flat-vector people with period costume, maps, date cards and stat
call-outs. Locations: title, map, wheat_field, outback, office_old, newspaper,
army_camp, palace, treasury, garden, river, mountain, dig_site, temple, sea,
village, battlefield, olympus, throne_room, museum, desert, cave.
Line extras: "card" {top,text} chapter card, "lower" lower-third text,
"stat" {text,sub} big number call-out.
"""
import math

import skia

from core import audio as A
from core.common import clamp, draw_text_outlined, ease_out, ease_out_back, font, hexc, paint, seeded, shade, with_alpha, wrap_text
from core.props import _text_block, prop_tree, prop_house, prop_table, prop_ship
from core.rig import FLAT, Pen, oval_path, poly_path, rrect_path, shape
from core.style import Style

GROUND = 905
INK = 0xFF2B2B3A


def grad(cv, x, y, w, h, c0, c1):
    sh = skia.GradientShader.MakeLinear([(x, y), (x, y + h)], [hexc(c0), hexc(c1)])
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), skia.Paint(Shader=sh))


# rough continent outline for maps, in 0..1 units (x right, y down)
AUSTRALIA = [(0.08, 0.42), (0.16, 0.30), (0.30, 0.25), (0.38, 0.14), (0.47, 0.20), (0.55, 0.10), (0.60, 0.22),
             (0.66, 0.06), (0.74, 0.20), (0.80, 0.36), (0.90, 0.50), (0.92, 0.66), (0.84, 0.80), (0.72, 0.88),
             (0.60, 0.80), (0.52, 0.86), (0.46, 0.74), (0.34, 0.70), (0.20, 0.76), (0.10, 0.70), (0.06, 0.56)]
ANATOLIA = [(0.05, 0.40), (0.15, 0.28), (0.35, 0.25), (0.55, 0.22), (0.80, 0.20), (0.95, 0.30), (0.96, 0.55),
            (0.85, 0.66), (0.62, 0.70), (0.45, 0.78), (0.28, 0.72), (0.15, 0.66), (0.08, 0.55)]
GREECE = [(0.10, 0.10), (0.40, 0.08), (0.55, 0.25), (0.48, 0.40), (0.60, 0.55), (0.50, 0.70), (0.58, 0.88),
          (0.40, 0.92), (0.30, 0.75), (0.22, 0.58), (0.30, 0.40), (0.12, 0.30)]
BLOB = [(0.1, 0.3), (0.3, 0.12), (0.6, 0.15), (0.85, 0.3), (0.9, 0.6), (0.7, 0.85), (0.4, 0.88), (0.15, 0.7)]
SHAPES = {"australia": AUSTRALIA, "anatolia": ANATOLIA, "greece": GREECE, "generic": BLOB}


class Flat(Style):
    name = "history"
    W, H, fps = 1920, 1080, 24
    world_w, world_h = 2400, 1080
    ground_y = GROUND
    geom = FLAT
    pen = Pen("color", ink=INK, outline=4.5)
    bg = 0xFFF4EBDD
    shadow = 0xFF2B2B3A
    voice, speed = "bm_george+bm_fable", 1.05  # Wait, That Happened?'s own narrator (blend: no stock Kokoro voice)
    gap = 0.22
    lead_in = 0.3
    tail = 2.0
    fade_out = 1.0
    default_trans = "dissolve"
    trans_dur = 0.35
    zoom = {"wide": 1.0, "medium": 1.45, "close": 2.1, "extreme": 2.9}
    head_frac = {"medium": 0.34, "close": 0.40, "extreme": 0.42}
    char_scale = 0.95
    char_h = 555
    wide_y = 540
    captions = False
    scene_sfx = "whoosh"
    default_music = "mystery"
    music_db, sfx_db = -25, -11
    default_move = "push"
    crowd_lift = 55

    def make_vignette(self):
        return super().make_vignette(0.18)

    def make_grain(self):
        return None

    # ------------------------------------------------------------ scenes
    def draw_scene(self, cv, name, label):
        fn = getattr(self, f"scene_{name}", None) if name != "sfx" else None
        if fn is None:
            raise KeyError(f"unknown scene '{name}' for history style")
        fn(cv, label)

    def _sky(self, cv, c0="#8FD3FF", c1="#E6F6FF", sun=True):
        grad(cv, 0, 0, self.world_w, GROUND, c0, c1)
        if sun:
            g = skia.Paint(AntiAlias=True, Color=0x55FFF3A0)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 50))
            cv.drawCircle(1950, 210, 150, g)
            cv.drawCircle(1950, 210, 90, paint(hexc("#FFE36E")))

    def _clouds(self, cv, n=4, seed="c", alpha=235):
        rng = seeded(seed)
        for _ in range(n):
            x, y, s = rng.uniform(0, 2400), rng.uniform(80, 380), rng.uniform(0.6, 1.1)
            p = paint(with_alpha(0xFFFFFFFF, alpha))
            for dx, dy, r in ((0, 0, 60), (60, -26, 75), (130, 0, 60), (65, 20, 65)):
                cv.drawCircle(x + dx * s, y + dy * s, r * s, p)

    def _hills(self, cv, color, y, amp=70, seed=1):
        p = skia.Path()
        p.moveTo(0, y)
        for i in range(13):
            x = i * 200
            p.quadTo(x + 100, y - amp * (0.5 + 0.5 * math.sin(i * 1.7 + seed)), x + 200, y)
        p.lineTo(2400, GROUND + 10); p.lineTo(0, GROUND + 10); p.close()
        cv.drawPath(p, paint(hexc(color)))

    def _ground(self, cv, c0, c1):
        grad(cv, 0, GROUND - 30, self.world_w, self.world_h - GROUND + 30, c0, c1)

    def _place(self, cv, fn, x, y=GROUND, s=1.0, **p):
        cv.save(); cv.translate(x, y); cv.scale(s, s)
        fn(cv, self.pen, p, 0, 1)
        cv.restore()

    def _column(self, cv, x, top, bottom, w=90, color="#F1E9DA"):
        shape(cv, self.pen, rrect_path(x - w / 2 - 14, top - 30, w + 28, 32, 6), color)
        shape(cv, self.pen, rrect_path(x - w / 2, top, w, bottom - top, 4), color, shade_side=1)
        for i in range(1, 4):
            cv.drawLine(x - w / 2 + i * w / 4, top + 6, x - w / 2 + i * w / 4, bottom - 6, paint(with_alpha(INK, 50), stroke=3))
        shape(cv, self.pen, rrect_path(x - w / 2 - 14, bottom - 4, w + 28, 30, 6), color)

    def scene_title(self, cv, label):
        grad(cv, 0, 0, self.world_w, self.world_h, "#1E2A47", "#3B4C7A")
        rng = seeded("t")
        for _ in range(40):
            cv.drawCircle(rng.uniform(0, 2400), rng.uniform(0, 1080), rng.uniform(40, 160), paint(0x0CFFFFFF))
        if label:
            f = font("Black", 120)
            lines = wrap_text(f, label.upper(), 1600)
            for j, l in enumerate(lines):
                draw_text_outlined(cv, l, 1200, 520 - (len(lines) - 1) * 65 + j * 130, f, 0xFFFFD21F, 0xFF101525, 14)

    def scene_map(self, cv, label, shape_name="generic"):
        grad(cv, 0, 0, self.world_w, self.world_h, "#7FC3E8", "#5AA7D6")
        for x in range(0, 2400, 120):
            cv.drawLine(x, 0, x, 1080, paint(0x22FFFFFF, stroke=2))
        for y in range(0, 1080, 120):
            cv.drawLine(0, y, 2400, y, paint(0x22FFFFFF, stroke=2))
        lbl = label or ""
        key = "generic"
        if lbl.startswith("@"):
            key, _, lbl = lbl[1:].partition(":")
        pts = SHAPES.get(key, BLOB)
        x0, y0, w, h = 520, 90, 1360, 900
        path = poly_path([(x0 + px * w, y0 + py * h) for px, py in pts])
        sh = skia.Path(path)
        m = skia.Matrix(); m.setTranslate(14, 18); sh.transform(m)
        cv.drawPath(sh, paint(0x33000000))
        cv.drawPath(path, paint(hexc("#E9D7A6")))
        cv.drawPath(path, paint(hexc("#C9A86A"), stroke=10))
        cv.drawPath(path, paint(INK, stroke=4))
        # compass
        cv.save(); cv.translate(2180, 860)
        shape(cv, self.pen, oval_path(0, 0, 80, 80), "#FFFFFF")
        shape(cv, self.pen, poly_path([(0, -70), (16, 0), (0, 70), (-16, 0)]), "#E8344E", 0.6)
        f = font("Black", 34)
        cv.drawString("N", -f.measureText("N") / 2, -86, f, paint(INK))
        cv.restore()
        if lbl:
            f = font("Black", 74)
            tw = f.measureText(lbl.upper())
            shape(cv, self.pen, rrect_path(1200 - tw / 2 - 40, 30, tw + 80, 110, 24), "#FFFFFF")
            cv.drawString(lbl.upper(), 1200 - tw / 2, 110, f, paint(INK))

    def scene_wheat_field(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 4, "wf")
        self._hills(cv, "#B9C98A", 640, 60)
        grad(cv, 0, 640, 2400, 300, "#F1C35B", "#E2A93E")
        for y in range(660, 900, 26):
            for x in range(-20, 2420, 34):
                o = (y // 26) % 2 * 17
                cv.drawLine(x + o, y, x + o + 6, y - 22, paint(hexc("#C98B2E"), stroke=4))
        for x in range(60, 2400, 220):  # fence
            shape(cv, self.pen, rrect_path(x, 700, 18, 190, 4), "#8B5E3C", 0.6)
        for y in (740, 800):
            cv.drawLine(0, y, 2400, y, paint(hexc("#8B5E3C"), stroke=8))
        self._place(cv, prop_house, 300, 690, 0.6, color="#E9D2B0", roof="#A8473A")
        self._ground(cv, "#D9B26A", "#B98D4C")
        if label:
            self._sign(cv, 1950, label)

    def _sign(self, cv, x, label):
        cv.save(); cv.translate(x, GROUND)
        shape(cv, self.pen, rrect_path(-9, -300, 18, 300, 4), "#7A5A3C")
        shape(cv, self.pen, rrect_path(-200, -400, 400, 120, 10), "#FFF4D6")
        _text_block(cv, self.pen, label, 0, -340, 360, 90, "#2A1D17")
        cv.restore()

    def scene_outback(self, cv, label):
        self._sky(cv, "#7CC6F2", "#FCE8C8")
        self._hills(cv, "#C26A3A", 700, 90, 3)
        grad(cv, 0, 700, 2400, 300, "#D9824A", "#C46E38")
        rng = seeded("scrub")
        for _ in range(26):
            x, y = rng.uniform(0, 2400), rng.uniform(720, 880)
            r = rng.uniform(18, 40)
            cv.drawCircle(x, y, r, paint(hexc("#7C8B4A")))
        for x, s in ((200, 0.9), (2150, 1.1)):
            self._place(cv, prop_tree, x, 880, s, color="#8FA35A")
        self._ground(cv, "#D07A42", "#B5612F")
        if label:
            self._sign(cv, 1950, label)

    def scene_office_old(self, cv, label):
        grad(cv, 0, 0, 2400, GROUND, "#7B4E2E", "#5E3A21")
        for x in range(0, 2400, 200):
            shape(cv, self.pen, rrect_path(x + 20, 120, 160, 520, 8), "#8A5A36", 0.5)
        cv.drawRect(skia.Rect.MakeXYWH(0, 660, 2400, 20), paint(hexc("#4A2E18")))
        # window
        shape(cv, self.pen, rrect_path(950, 140, 500, 420, 8), "#F2E6C9")
        grad(cv, 975, 165, 450, 370, "#9BD4FF", "#E6F6FF")
        cv.drawLine(1200, 165, 1200, 535, paint(hexc("#F2E6C9"), stroke=14))
        cv.drawLine(975, 350, 1425, 350, paint(hexc("#F2E6C9"), stroke=14))
        # flag
        cv.save(); cv.translate(1700, GROUND)
        cv.drawLine(0, 0, 0, -560, paint(hexc("#C9A23A"), stroke=12))
        shape(cv, self.pen, poly_path([(0, -550), (220, -530), (220, -380), (0, -400)]), "#1F3B8A")
        cv.restore()
        # desk
        cv.save(); cv.translate(700, GROUND)
        shape(cv, self.pen, rrect_path(-330, -270, 660, 40, 8), "#5A3A22")
        shape(cv, self.pen, rrect_path(-310, -235, 620, 235, 8), "#6B4628", shade_side=1)
        shape(cv, self.pen, rrect_path(-200, -320, 150, 50, 6), "#F5EEDC", 0.5)
        shape(cv, self.pen, oval_path(160, -300, 40, 30), "#2B2B3A", 0.5)
        cv.restore()
        grad(cv, 0, GROUND - 25, 2400, 220, "#7A2E2E", "#5C2020")
        if label:
            shape(cv, self.pen, rrect_path(1580, 120, 400, 90, 8), "#C9A23A")
            _text_block(cv, self.pen, label, 1780, 165, 370, 60, "#2A1D17")

    def scene_newspaper(self, cv, label):
        grad(cv, 0, 0, 2400, 1080, "#3B3A36", "#24231F")
        cv.save(); cv.translate(1200, 560); cv.rotate(-3)
        shape(cv, self.pen, rrect_path(-640, -500, 1280, 1000, 6), "#F3EEDF")
        f = font("Black", 64)
        cv.drawString("THE DAILY CHRONICLE", -f.measureText("THE DAILY CHRONICLE") / 2, -410, f, paint(INK))
        cv.drawLine(-600, -380, 600, -380, paint(INK, stroke=4))
        cv.drawLine(-600, -368, 600, -368, paint(INK, stroke=2))
        _text_block(cv, self.pen, label or "EXTRA! EXTRA!", 0, -230, 1150, 220, "#1A1A1A")
        shape(cv, self.pen, rrect_path(-600, -90, 520, 420, 4), "#CFC8B6", 0.5)
        for i in range(14):
            y = -80 + i * 30
            cv.drawLine(-40, y, 600, y, paint(with_alpha(INK, 90), stroke=8))
        for i in range(5):
            y = 360 + i * 30
            cv.drawLine(-600, y, 600, y, paint(with_alpha(INK, 90), stroke=8))
        cv.restore()

    def scene_army_camp(self, cv, label):
        self._sky(cv, "#8CCBF0", "#F6E7C8")
        self._hills(cv, "#C9844E", 720, 50, 5)
        grad(cv, 0, 720, 2400, 200, "#D08B52", "#BF7843")
        for x in (350, 800, 1900):
            cv.save(); cv.translate(x, 860)
            shape(cv, self.pen, poly_path([(-200, 0), (0, -230), (200, 0)]), "#8C9466", shade_side=1)
            shape(cv, self.pen, poly_path([(-50, 0), (0, -120), (50, 0)]), "#3B3F2C")
            cv.restore()
        # truck
        cv.save(); cv.translate(1350, 880)
        shape(cv, self.pen, rrect_path(-260, -200, 340, 150, 10), "#6B7A4A", shade_side=1)
        shape(cv, self.pen, rrect_path(80, -170, 150, 120, 14), "#5C6A3E")
        shape(cv, self.pen, rrect_path(110, -150, 80, 50, 6), "#BFE6FF", 0.5)
        for x in (-170, 150):
            shape(cv, self.pen, oval_path(x, -45, 48, 48), "#222")
        cv.restore()
        self._ground(cv, "#C27A44", "#A8662F")
        if label:
            self._sign(cv, 2150, label)

    def scene_palace(self, cv, label):
        grad(cv, 0, 0, 2400, GROUND, "#F6E3B5", "#E9CB86")
        for x in range(150, 2400, 330):
            self._column(cv, x, 140, GROUND - 30, 100, "#F4E7C6")
        shape(cv, self.pen, rrect_path(-20, 60, 2440, 90, 0), "#E2C27A")
        for x in range(0, 2400, 60):
            cv.drawRect(skia.Rect.MakeXYWH(x, 125, 30, 25), paint(hexc("#C9A23A")))
        for x in (900, 1500):  # gold vases & curtains
            shape(cv, self.pen, rrect_path(x - 60, 150, 120, 500, 50), "#B3263A", 0.6)
        grad(cv, 0, GROUND - 30, 2400, 230, "#D8B46A", "#B88F45")
        for x in range(0, 2400, 160):
            cv.drawLine(x, GROUND - 30, x - 80, 1080, paint(0x22000000, stroke=3))
        if label:
            shape(cv, self.pen, rrect_path(950, 180, 500, 100, 12), "#FFD21F")
            _text_block(cv, self.pen, label, 1200, 230, 460, 70, "#5A3A10")

    def scene_treasury(self, cv, label):
        grad(cv, 0, 0, 2400, GROUND, "#5A4632", "#3E2F20")
        for x in range(0, 2400, 120):
            for y in range(0, GROUND, 80):
                o = 60 if (y // 80) % 2 else 0
                cv.drawRect(skia.Rect.MakeXYWH(x + o, y, 116, 76), paint(0x18FFFFFF))
        rng = seeded("gold")
        for cx, cy, n in ((400, 880, 26), (1950, 880, 30), (1200, 900, 10)):
            for i in range(n):
                x = cx + rng.uniform(-220, 220) * (1 - i / n)
                y = cy - i * 9
                shape(cv, self.pen, oval_path(x, y, 34, 14), "#FFC928", 0.4)
        g = skia.Paint(AntiAlias=True, Color=0x44FFD21F)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 120))
        cv.drawCircle(1200, 600, 600, g)
        grad(cv, 0, GROUND - 20, 2400, 200, "#6B5236", "#4E3B26")

    def scene_garden(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 3, "g")
        self._hills(cv, "#9CCB7A", 650, 60, 2)
        rng = seeded("rose")
        for x in range(-40, 2440, 160):
            shape(cv, self.pen, oval_path(x, 790, 110, 90), "#4E9E43", 0.6)
            for _ in range(5):
                rx, ry = x + rng.uniform(-70, 70), 790 + rng.uniform(-60, 40)
                cv.drawCircle(rx, ry, 16, paint(hexc(rng.choice(["#E8344E", "#FF7A9A", "#FFD21F"]))))
        self._column(cv, 300, 380, 860, 70, "#F1E9DA")
        self._column(cv, 2100, 380, 860, 70, "#F1E9DA")
        self._ground(cv, "#8CC56E", "#6DAA52")
        if label:
            self._sign(cv, 1900, label)

    def scene_river(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 3, "r")
        self._hills(cv, "#8DBF72", 620, 80, 4)
        grad(cv, 0, 640, 2400, 300, "#6DAA52", "#5D9947")
        p = skia.Path()
        p.moveTo(0, 780)
        p.cubicTo(700, 720, 1400, 860, 2400, 760)
        p.lineTo(2400, 1080); p.lineTo(0, 1080); p.close()
        cv.drawPath(p, paint(hexc("#5AB3E6")))
        rng = seeded("glint")
        for _ in range(60):
            x, y = rng.uniform(0, 2400), rng.uniform(800, 1070)
            cv.drawLine(x, y, x + 30, y, paint(0x88FFFFFF, stroke=4))
        if label:
            self._sign(cv, 300, label)

    def scene_mountain(self, cv, label):
        self._sky(cv, "#9AD0F5", "#EAF6FF")
        for (x, w, h, c) in ((600, 900, 650, "#8C8FA8"), (1500, 1100, 780, "#7A7E99"), (2200, 700, 520, "#9598B0")):
            shape(cv, self.pen, poly_path([(x - w / 2, GROUND), (x, GROUND - h), (x + w / 2, GROUND)]), c)
            shape(cv, self.pen, poly_path([(x - w * 0.12, GROUND - h * 0.78), (x, GROUND - h), (x + w * 0.12, GROUND - h * 0.78), (x, GROUND - h * 0.72)]), "#FFFFFF", 0.6)
        self._clouds(cv, 5, "m", 200)
        self._ground(cv, "#7EAE5C", "#628F45")
        if label:
            self._sign(cv, 2050, label)

    def scene_dig_site(self, cv, label):
        self._sky(cv, "#8FCBF0", "#F7EBD2")
        p = skia.Path()
        p.moveTo(500, GROUND); p.quadTo(1200, 160, 1900, GROUND); p.close()
        shape(cv, self.pen, p, "#B89A6A")
        cv.drawRect(skia.Rect.MakeXYWH(1100, 640, 200, 265), paint(hexc("#3A2A1A")))
        cv.drawRect(skia.Rect.MakeXYWH(1100, 640, 200, 265), self.pen.line())
        for x in (1080, 1320):
            cv.drawLine(x, 620, x, GROUND, paint(hexc("#7A5A3C"), stroke=14))
        cv.drawLine(1060, 630, 1340, 630, paint(hexc("#7A5A3C"), stroke=14))
        self._ground(cv, "#D3B07A", "#B8935C")
        for x in (250, 2150):
            cv.save(); cv.translate(x, GROUND)
            shape(cv, self.pen, poly_path([(-120, 0), (0, -170), (120, 0)]), "#E9E2D0")
            cv.restore()
        if label:
            self._sign(cv, 2100, label)

    def scene_temple(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 3, "tp")
        shape(cv, self.pen, poly_path([(500, 260), (1200, 60), (1900, 260)]), "#F1E9DA")
        shape(cv, self.pen, rrect_path(480, 250, 1440, 60, 4), "#E6DCC6")
        for x in range(580, 1900, 180):
            self._column(cv, x, 340, GROUND - 60, 90)
        for i in range(3):
            shape(cv, self.pen, rrect_path(440 - i * 40, GROUND - 60 + i * 30, 1520 + i * 80, 32, 4), "#E6DCC6")
        self._ground(cv, "#C9B48A", "#AE9970")
        if label:
            f = font("Black", 54)
            cv.drawString(label.upper(), 1200 - f.measureText(label.upper()) / 2, 225, f, paint(INK))

    def scene_sea(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 4, "s")
        grad(cv, 0, 620, 2400, 460, "#3E8FCB", "#235F8F")
        self._place(cv, prop_ship, 1500, 760, 0.9, text=label or "")

    def scene_village(self, cv, label):
        self._sky(cv)
        self._clouds(cv, 3, "v")
        self._hills(cv, "#9CCB7A", 660, 70, 6)
        for x, c in ((250, "#E9D2B0"), (700, "#D9C09A"), (1750, "#E6CFA8"), (2200, "#D4B990")):
            self._place(cv, prop_house, x, 870, 0.75, color=c, roof="#9B6A3F")
        self._ground(cv, "#B9A57A", "#9C8A62")
        if label:
            self._sign(cv, 1250, label)

    def scene_battlefield(self, cv, label):
        self._sky(cv, "#B8A68E", "#E8D6B8", sun=False)
        rng = seeded("smoke")
        for _ in range(14):
            cv.drawCircle(rng.uniform(0, 2400), rng.uniform(300, 700), rng.uniform(80, 200), paint(0x33FFFFFF))
        self._hills(cv, "#8E7A5A", 700, 50, 7)
        self._ground(cv, "#8A7454", "#6E5B40")
        if label:
            self._sign(cv, 2100, label)

    def scene_olympus(self, cv, label):
        grad(cv, 0, 0, 2400, 1080, "#7FB2FF", "#FFE7B0")
        rng = seeded("ol")
        for _ in range(30):
            x, y, r = rng.uniform(0, 2400), rng.uniform(700, 1080), rng.uniform(80, 180)
            cv.drawCircle(x, y, r, paint(0xEEFFFFFF))
        for x in range(500, 1950, 240):
            self._column(cv, x, 200, GROUND - 40, 80, "#FFF6E0")
        shape(cv, self.pen, rrect_path(420, 150, 1560, 60, 6), "#FFD98A")
        g = skia.Paint(AntiAlias=True, Color=0x55FFF3A0)
        g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 120))
        cv.drawCircle(1200, 300, 500, g)

    def scene_throne_room(self, cv, label):
        grad(cv, 0, 0, 2400, GROUND, "#7A2E2E", "#4E1B1B")
        for x in range(200, 2400, 400):
            shape(cv, self.pen, rrect_path(x - 70, 60, 140, 480, 8), "#C9A23A", 0.6)
            shape(cv, self.pen, poly_path([(x - 70, 540), (x + 70, 540), (x, 600)]), "#C9A23A", 0.6)
        cv.save(); cv.translate(1200, GROUND)
        shape(cv, self.pen, rrect_path(-150, -520, 300, 440, 40), "#FFC928", shade_side=1)
        shape(cv, self.pen, rrect_path(-200, -120, 400, 120, 10), "#E0A92A")
        cv.restore()
        grad(cv, 0, GROUND - 20, 2400, 200, "#C9A23A", "#9C7C2A")
        cv.drawRect(skia.Rect.MakeXYWH(900, GROUND - 20, 600, 200), paint(hexc("#B3263A")))

    def scene_museum(self, cv, label):
        grad(cv, 0, 0, 2400, GROUND, "#EDEBE6", "#D8D4CB")
        for x in (500, 1200, 1900):
            shape(cv, self.pen, rrect_path(x - 200, 160, 400, 300, 6), "#C9A06A")
            shape(cv, self.pen, rrect_path(x - 180, 180, 360, 260, 4), "#9DB7C9", 0.5)
            shape(cv, self.pen, rrect_path(x - 90, 560, 180, 345, 6), "#FFFFFF", shade_side=1)
        grad(cv, 0, GROUND - 20, 2400, 200, "#BDB6A8", "#9E9788")
        if label:
            shape(cv, self.pen, rrect_path(950, 40, 500, 90, 8), "#FFFFFF")
            _text_block(cv, self.pen, label, 1200, 85, 460, 60, "#2A1D17")

    def scene_cave(self, cv, label):
        """Inside a Stone Age cave: rock walls, ochre paintings and hand stencils, a campfire on the right.
        The paintings sit above head height around the middle (world x 1000-1400) so vertical shots see them."""
        grad(cv, 0, 0, 2400, GROUND, "#3A2C24", "#5A4334")
        rng = seeded("cave")
        for _ in range(26):  # rock lumps on the back wall
            x, y, r = rng.uniform(0, 2400), rng.uniform(80, 820), rng.uniform(60, 170)
            cv.drawCircle(x, y, r, paint(with_alpha(0xFF7A6150, rng.randint(25, 60))))
        glow = skia.Paint(AntiAlias=True, Color=0x66FF9A3C)
        glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 160))
        cv.drawCircle(1450, 760, 420, glow)
        ochre, dark = with_alpha(0xFFC4532E, 215), with_alpha(0xFF2A1A12, 200)
        # an aurochs-like animal in red ochre
        a = skia.Path()
        a.moveTo(1010, 250); a.cubicTo(1050, 190, 1190, 180, 1250, 225); a.cubicTo(1275, 205, 1300, 205, 1312, 222)
        a.lineTo(1296, 252); a.cubicTo(1290, 282, 1262, 290, 1244, 280); a.lineTo(1236, 330); a.lineTo(1220, 330)
        a.lineTo(1214, 290); a.cubicTo(1150, 300, 1090, 298, 1050, 288); a.lineTo(1044, 335); a.lineTo(1028, 335)
        a.lineTo(1022, 285); a.cubicTo(998, 278, 994, 262, 1010, 250); a.close()
        cv.drawPath(a, paint(ochre))
        cv.drawLine(1300, 214, 1322, 186, paint(ochre, stroke=7))  # horn
        for x, y, s in ((1060, 420, 1.0), (1150, 455, 0.85), (1330, 410, 0.95)):  # hand stencils
            cv.drawCircle(x, y, 70 * s, paint(with_alpha(0xFFC4532E, 70)))
            cv.drawOval(skia.Rect.MakeXYWH(x - 22 * s, y - 14 * s, 44 * s, 50 * s), paint(dark))
            for i, (dx, ln) in enumerate(((-20, 34), (-8, 46), (5, 48), (17, 40))):
                cv.drawLine(x + dx * s, y - 8 * s, x + dx * s * 1.2, y - (8 + ln) * s, paint(dark, stroke=10 * s))
            cv.drawLine(x + 22 * s, y + 10 * s, x + 44 * s, y - 6 * s, paint(dark, stroke=10 * s))
        for i in range(7):  # rows of dots
            cv.drawCircle(1180 + i * 22, 380, 7, paint(ochre))
        for x in range(0, 2400, 150):  # stalactites
            h = rng.uniform(40, 130)
            shape(cv, self.pen, poly_path([(x, -10), (x + 70, -10), (x + 35 + rng.uniform(-10, 10), h)]), "#4A382C")
        self._ground(cv, "#6B5444", "#4E3C30")
        cv.save(); cv.translate(1450, GROUND + 10)  # campfire
        for dx, ang in ((-50, 18), (50, -18)):
            cv.save(); cv.translate(dx * 0.4, 0); cv.rotate(ang)
            shape(cv, self.pen, rrect_path(-70, -14, 140, 28, 10), "#7A4A2A")
            cv.restore()
        shape(cv, self.pen, poly_path([(-55, -10), (-30, -120), (-8, -60), (5, -170), (28, -70), (48, -115), (60, -10)]), "#FF8A2A")
        shape(cv, self.pen, poly_path([(-28, -10), (-10, -80), (5, -110), (18, -70), (30, -10)]), "#FFD45A", 0.4)
        cv.restore()
        if label:
            f = font("Black", 50)
            cv.drawString(label.upper(), 1200 - f.measureText(label.upper()) / 2, 560, f, paint(ochre))

    def scene_desert(self, cv, label):
        self._sky(cv, "#8FCBF0", "#FFE9BF")
        for (x, w, h) in ((700, 800, 360), (1700, 600, 260)):
            shape(cv, self.pen, poly_path([(x - w / 2, GROUND - 120), (x, GROUND - 120 - h), (x + w / 2, GROUND - 120)]), "#E3B562", shade_side=1)
        self._hills(cv, "#EBC27A", 780, 70, 8)
        self._ground(cv, "#E8BE73", "#D3A55A")
        if label:
            self._sign(cv, 2100, label)

    # ------------------------------------------------------------ overlays
    def draw_scene_dynamic(self, cv, name, label, t):
        if name in ("wheat_field", "garden", "river", "village", "temple", "sea", "mountain"):
            for i in range(2):
                x = (t * (10 + i * 6) + i * 1100) % 2900 - 250
                p = paint(0xDDFFFFFF)
                for dx, dy, r in ((0, 0, 55), (55, -24, 68), (120, 0, 55)):
                    cv.drawCircle(x + dx, 140 + i * 160 + dy, r, p)
        if name == "sea":
            for i in range(10):
                x = (i * 260 + t * 40) % 2600 - 100
                cv.drawArc(skia.Rect.MakeXYWH(x, 700 + (i % 3) * 110, 120, 40), 200, 140, False, paint(0x88FFFFFF, stroke=5))
        if name == "treasury":
            rng = seeded("tw")
            for i in range(14):
                x, y = rng.uniform(100, 2300), rng.uniform(500, 880)
                a = max(0, math.sin(t * 3 + i * 1.3))
                s = 14 * a
                cv.drawPath(poly_path([(x, y - s * 2), (x + s * 0.4, y), (x, y + s * 2), (x - s * 0.4, y)]), paint(with_alpha(0xFFFFFFFF, int(255 * a))))

    def draw_cards(self, cv, ls, t):
        L = ls.raw
        lt = t - ls.start
        dur = ls.end - ls.start
        if L.get("card"):
            c = L["card"]
            a = clamp(lt / 0.3) * clamp((dur - lt) / 0.3)
            cv.drawRect(skia.Rect.MakeWH(self.W, self.H), paint(with_alpha(0xFF1E2A47, int(245 * a))))
            k = ease_out_back(clamp(lt / 0.45))
            cv.save(); cv.translate(self.W / 2, self.H / 2); cv.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
            if c.get("top"):
                f = font("ExtraBold", 50)
                s = c["top"].upper()
                cv.drawString(s, -f.measureText(s) / 2, -120, f, paint(with_alpha(0xFFFFD21F, int(255 * a))))
            f = font("Black", 110)
            lines = wrap_text(f, c.get("text", "").upper(), 1600)
            for j, l in enumerate(lines):
                draw_text_outlined(cv, l, 0, 30 + j * 120 - (len(lines) - 1) * 60, f, with_alpha(0xFFFFFFFF, int(255 * a)), with_alpha(0xFF101525, int(255 * a)), 12, shadow=False)
            cv.restore()
        if L.get("lower"):
            a = clamp(lt / 0.3) * clamp((dur - lt) / 0.3)
            x = -400 * (1 - ease_out(clamp(lt / 0.4)))
            f = font("ExtraBold", 46)
            s = L["lower"]
            tw = f.measureText(s)
            cv.save(); cv.translate(x, 0)
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(70, 900, tw + 80, 92), 16, 16), paint(with_alpha(0xFF1E2A47, int(235 * a))))
            cv.drawRect(skia.Rect.MakeXYWH(70, 900, 14, 92), paint(with_alpha(0xFFFFD21F, int(255 * a))))
            cv.drawString(s, 120, 962, f, paint(with_alpha(0xFFFFFFFF, int(255 * a))))
            cv.restore()
        if L.get("stat"):
            s = L["stat"]
            a = clamp((dur - lt) / 0.3)
            k = ease_out_back(clamp(lt / 0.4))
            cv.save(); cv.translate(self.W - 330, 220); cv.scale(k, k)
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-270, -150, 540, 300), 30, 30), paint(with_alpha(0xFFFFFFFF, int(240 * a))))
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-270, -150, 540, 300), 30, 30), paint(with_alpha(INK, int(255 * a)), stroke=6))
            txt = s.get("text", "")
            if "count_to" in s:
                v = s.get("count_from", 0) + (s["count_to"] - s.get("count_from", 0)) * ease_out(clamp(lt / max(0.6, dur * 0.7)))
                txt = txt.replace("{n}", f"{v:,.0f}")
            f = font("Black", 112)
            while f.measureText(txt) > 500 and f.getSize() > 40:
                f = font("Black", f.getSize() * 0.9)
            cv.drawString(txt, -f.measureText(txt) / 2, 20, f, paint(with_alpha(0xFFE8344E, int(255 * a))))
            f2 = font("ExtraBold", 40)
            sub = s.get("sub", "").upper()
            cv.drawString(sub, -f2.measureText(sub) / 2, 100, f2, paint(with_alpha(INK, int(255 * a))))
            cv.restore()

    def thumbnail(self, cv, spec):
        f = font("Black", 120)
        lines = wrap_text(f, spec.get("text", "").upper(), 760)
        x = spec.get("x", 330)
        for j, l in enumerate(lines):
            col = 0xFFFFD21F if j == len(lines) - 1 else 0xFFFFFFFF
            draw_text_outlined(cv, l, x, 150 + j * 128, f, col, 0xFF101525, 18)

    def music(self, duration, mood, seed=1):
        return A.music_cartoon(duration, mood or "mystery", seed)


STYLE = Flat()
